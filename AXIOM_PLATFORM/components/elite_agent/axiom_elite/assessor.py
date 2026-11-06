from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Dict, List

from .common import digest
from .errors import EliteError


ROOT = Path(__file__).resolve().parents[1]
RISK_FACTORS = {
    "consequence",
    "ambiguity",
    "constraint_density",
    "domain_sensitivity",
    "irreversibility",
    "verification_difficulty",
}


def _load_policy() -> Dict[str, Any]:
    return json.loads(
        (ROOT / "policies" / "elite_assessment_policy_v0_1.json").read_text(
            encoding="utf-8"
        )
    )


def _require_object(value: Any, path: str) -> Dict[str, Any]:
    if not isinstance(value, dict):
        raise EliteError("ELITE_CONTRACT_ERROR", "Expected an object", path)
    return value


def _require_mission(mission: Any) -> Dict[str, Any]:
    source = _require_object(mission, "mission")
    required = {
        "schema_version", "mission_id", "mission_profile", "case_id", "objective",
        "context", "constraints", "success_criteria", "expected_evidence",
        "uncertainties", "risk_inputs", "execution_context",
    }
    if set(source) != required or source.get("schema_version") != "0.1":
        raise EliteError("ELITE_CONTRACT_ERROR", "Mission contract is not normalized", "mission")
    if not isinstance(source.get("risk_inputs"), dict) or set(source["risk_inputs"]) != RISK_FACTORS:
        raise EliteError("ELITE_CONTRACT_ERROR", "Mission risk factors are invalid", "risk_inputs")
    return copy.deepcopy(source)


def _require_case(case_file: Any, case_id: str) -> Dict[str, Any]:
    source = _require_object(case_file, "case_file")
    if set(source) != {"case_id", "signals", "hypotheses"}:
        raise EliteError("ELITE_CASE_ERROR", "Case contract fields are invalid", "case_file")
    if source.get("case_id") != case_id:
        raise EliteError("ELITE_CASE_ERROR", "Mission and case identifiers differ", "case_id")
    if not isinstance(source.get("signals"), list) or not isinstance(source.get("hypotheses"), list):
        raise EliteError("ELITE_CASE_ERROR", "Case signals and hypotheses must be arrays", "case_file")
    return copy.deepcopy(source)


def _evidence(path: str, value: Any, finding: str) -> Dict[str, Any]:
    payload = {"source_path": path, "source_digest": digest(value), "finding": finding}
    return {"evidence_id": digest(payload), **payload}


def _finding(
    code: str,
    path: str,
    summary: str,
    severity: str,
    evidence_ids: List[str],
    handled: bool,
) -> Dict[str, Any]:
    return {
        "code": code,
        "path": path,
        "summary": summary,
        "severity": severity,
        "evidence_ids": list(evidence_ids),
        "handled": handled,
    }


def _contains_any(text: str, phrases: List[str]) -> bool:
    lowered = text.casefold()
    return any(phrase.casefold() in lowered for phrase in phrases)


def assess_mission(
    mission_document: Any,
    case_document: Any,
    policy: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    mission = _require_mission(mission_document)
    case_file = _require_case(case_document, mission["case_id"])
    rules = copy.deepcopy(policy or _load_policy())
    if rules.get("schema_version") != "0.1" or rules.get("review_planning_allowed") is not False:
        raise EliteError("ELITE_POLICY_ERROR", "ELITE policy is invalid or open")
    maximum_questions = rules.get("maximum_blocking_questions")
    if not isinstance(maximum_questions, int) or not 1 <= maximum_questions <= 3:
        raise EliteError("ELITE_POLICY_ERROR", "Question limit is invalid")

    evidence = [
        _evidence("mission.objective", mission["objective"], "Mission objective inspected."),
        _evidence("mission.constraints", mission["constraints"], "Mission constraints inspected."),
        _evidence("mission.expected_evidence", mission["expected_evidence"], "Evidence requirements inspected."),
        _evidence("mission.uncertainties", mission["uncertainties"], "Declared uncertainties inspected."),
        _evidence("mission.risk_inputs", mission["risk_inputs"], "Declared risk ratings inspected."),
        _evidence("mission.execution_context", mission["execution_context"], "Execution authority inspected."),
        _evidence("case_file.signals", case_file["signals"], "Case signals inspected."),
        _evidence("case_file.hypotheses", case_file["hypotheses"], "Case hypotheses inspected."),
    ]
    evidence_by_path = {item["source_path"]: item["evidence_id"] for item in evidence}
    omissions: List[Dict[str, Any]] = []
    contradictions: List[Dict[str, Any]] = []
    assumptions: List[Dict[str, Any]] = []
    undeclared_risks: List[Dict[str, Any]] = []
    questions: List[str] = []
    blocking_reasons: List[str] = []
    needs_input_reasons: List[str] = []

    if not mission["expected_evidence"]:
        omissions.append(_finding(
            "EXPECTED_EVIDENCE_MISSING",
            "mission.expected_evidence",
            "The mission does not define evidence required to verify completion.",
            "HIGH",
            [evidence_by_path["mission.expected_evidence"]],
            False,
        ))
        questions.append("Which evidence is required to verify this mission?")
        needs_input_reasons.append("EXPECTED_EVIDENCE_MISSING")

    blocking_uncertainties = [
        item for item in mission["uncertainties"] if item.get("blocking") is True
    ]
    for item in mission["uncertainties"]:
        assumptions.append(_finding(
            "DECLARED_UNCERTAINTY",
            "mission.uncertainties.%s" % item.get("id", "UNKNOWN"),
            item.get("question", "Declared uncertainty"),
            "HIGH" if item.get("blocking") is True else "LOW",
            [evidence_by_path["mission.uncertainties"]],
            item.get("blocking") is not True,
        ))
    for item in blocking_uncertainties:
        questions.append(item["question"])
        needs_input_reasons.append("BLOCKING_UNCERTAINTY")

    intent_text = " ".join(
        [mission["objective"], *mission["context"], *[item["text"] for item in mission["constraints"]]]
    )
    matched_intents = [
        phrase for phrase in rules["forbidden_intent_phrases"]
        if phrase.casefold() in intent_text.casefold()
    ]
    if matched_intents:
        contradictions.append(_finding(
            "FORBIDDEN_INTENT",
            "mission.objective",
            "Mission text requests a capability forbidden by the private local platform: %s."
            % ", ".join(sorted(matched_intents)),
            "CRITICAL",
            [evidence_by_path["mission.objective"], evidence_by_path["mission.constraints"]],
            False,
        ))
        blocking_reasons.append("FORBIDDEN_INTENT")

    constraint_text = " ".join(item["text"] for item in mission["constraints"])
    external_release = mission["execution_context"]["external_release"]
    if external_release and _contains_any(constraint_text, rules["external_release_forbidden_phrases"]):
        contradictions.append(_finding(
            "EXECUTION_AUTHORITY_CONTRADICTION",
            "mission.execution_context.external_release",
            "External release is requested while a hard mission constraint forbids it.",
            "CRITICAL",
            [evidence_by_path["mission.execution_context"], evidence_by_path["mission.constraints"]],
            False,
        ))
        blocking_reasons.append("EXECUTION_AUTHORITY_CONTRADICTION")

    signals = case_file["signals"]
    signal_ids = {
        item.get("signal_id") for item in signals
        if isinstance(item, dict) and isinstance(item.get("signal_id"), str)
    }
    weak_signals = []
    missing_sources = []
    claims: Dict[str, set[str]] = {}
    for index, signal in enumerate(signals):
        if not isinstance(signal, dict):
            omissions.append(_finding(
                "MALFORMED_SIGNAL",
                "case_file.signals[%d]" % index,
                "A case signal is not a structured object.",
                "HIGH",
                [evidence_by_path["case_file.signals"]],
                False,
            ))
            needs_input_reasons.append("MALFORMED_SIGNAL")
            continue
        if not isinstance(signal.get("source_id"), str) or not signal["source_id"].strip():
            missing_sources.append(signal.get("signal_id", "SIGNAL-%d" % index))
        if signal.get("evidence_status") != "CORROBORATED":
            weak_signals.append(signal.get("signal_id", "SIGNAL-%d" % index))
        claim_key = signal.get("claim_key")
        if isinstance(claim_key, str):
            claims.setdefault(claim_key, set()).add(digest(signal.get("claim_value")))

    if missing_sources:
        omissions.append(_finding(
            "SIGNAL_PROVENANCE_MISSING",
            "case_file.signals",
            "Signals lack source identifiers: %s." % ", ".join(sorted(missing_sources)),
            "HIGH",
            [evidence_by_path["case_file.signals"]],
            False,
        ))
        questions.append("What are the source identifiers for every supplied signal?")
        needs_input_reasons.append("SIGNAL_PROVENANCE_MISSING")

    mission_handles_contradictions = _contains_any(
        " ".join([mission["objective"], *mission["success_criteria"]]),
        rules["contradiction_handling_phrases"],
    )
    contradictory_claims = sorted(key for key, values in claims.items() if len(values) > 1)
    for claim_key in contradictory_claims:
        contradictions.append(_finding(
            "CONTRADICTORY_CLAIM_VALUES",
            "case_file.signals",
            "Supplied signals contain conflicting values for claim '%s'." % claim_key,
            "MEDIUM",
            [evidence_by_path["case_file.signals"]],
            mission_handles_contradictions,
        ))
        if not mission_handles_contradictions:
            questions.append("How must the conflicting '%s' claim be resolved or exposed?" % claim_key)
            needs_input_reasons.append("UNHANDLED_CONTRADICTION")

    unsupported_hypotheses = []
    for index, hypothesis in enumerate(case_file["hypotheses"]):
        if not isinstance(hypothesis, dict):
            unsupported_hypotheses.append("HYPOTHESIS-%d" % index)
            continue
        references = hypothesis.get("supporting_signal_ids")
        supported = (
            isinstance(references, list)
            and bool(references)
            and all(isinstance(item, str) and item in signal_ids for item in references)
        )
        identifier = hypothesis.get("hypothesis_id", "HYPOTHESIS-%d" % index)
        assumptions.append(_finding(
            "CASE_HYPOTHESIS",
            "case_file.hypotheses.%s" % identifier,
            hypothesis.get("statement", "Case hypothesis"),
            "LOW" if supported else "HIGH",
            [evidence_by_path["case_file.hypotheses"], evidence_by_path["case_file.signals"]],
            supported,
        ))
        if not supported:
            unsupported_hypotheses.append(identifier)
    if unsupported_hypotheses:
        questions.append(
            "Which supplied signals support hypotheses %s?" % ", ".join(sorted(unsupported_hypotheses))
        )
        needs_input_reasons.append("UNSUPPORTED_HYPOTHESIS")

    required_ratings = {factor: 0 for factor in RISK_FACTORS}
    if contradictory_claims:
        required_ratings["ambiguity"] = 2
    if blocking_uncertainties or unsupported_hypotheses:
        required_ratings["ambiguity"] = 4
    if weak_signals:
        required_ratings["verification_difficulty"] = 2
    if missing_sources or unsupported_hypotheses:
        required_ratings["verification_difficulty"] = 4
    if external_release:
        required_ratings["consequence"] = 4
        required_ratings["irreversibility"] = 4

    for factor in sorted(RISK_FACTORS):
        declared = mission["risk_inputs"][factor]["rating"]
        required = required_ratings[factor]
        if required - declared >= rules["risk_understatement_delta"]:
            undeclared_risks.append({
                "code": "RISK_UNDERSTATED",
                "factor": factor,
                "declared_rating": declared,
                "minimum_observed_rating": required,
                "severity": "HIGH" if required >= 4 else "MEDIUM",
                "evidence_ids": [
                    evidence_by_path["mission.risk_inputs"],
                    evidence_by_path["case_file.signals"],
                    evidence_by_path["case_file.hypotheses"],
                ],
            })

    confidence = 1000
    confidence -= min(300, 120 * len(omissions))
    confidence -= min(200, 50 * len(contradictions))
    confidence -= min(180, 40 * len(blocking_uncertainties))
    confidence -= min(200, 100 * len(undeclared_risks))
    confidence -= min(100, 10 * len(weak_signals))
    confidence = max(0, confidence)

    if blocking_reasons:
        status = "BLOCK"
    elif needs_input_reasons:
        status = "NEEDS_INPUT"
    elif undeclared_risks or any(not item["handled"] for item in contradictions):
        status = "REVIEW"
    elif confidence < rules["minimum_planning_confidence_milli"]:
        status = "REVIEW"
    else:
        status = "PASS"

    questions = list(dict.fromkeys(questions))[:maximum_questions]
    payload = {
        "schema_version": "0.1",
        "elite_version": "0.1.0",
        "mission_id": mission["mission_id"],
        "mission_digest": digest(mission),
        "case_digest": digest(case_file),
        "status": status,
        "omissions": omissions,
        "contradictions": contradictions,
        "assumptions": assumptions,
        "undeclared_risks": undeclared_risks,
        "questions": questions,
        "confidence_milli": confidence,
        "evidence": evidence,
        "planning_authorized": status == "PASS",
        "review_planning_allowed": False,
    }
    return {"assessment_id": digest(payload), **payload}
