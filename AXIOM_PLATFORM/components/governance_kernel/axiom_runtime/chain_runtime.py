"""Deterministic contract enforcement for recorded AXIOM chain envelopes.

This module validates evidence produced by the four upstream GPT stages and
computes the fifth-stage decisions. It intentionally performs no GPT call,
network request, content generation or publication action.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from .common import RUNTIME_VERSION, stable_run_id, utc_now


UPSTREAM_COMPONENTS = ("PROMPTY", "AXIOM_ELITE", "VALIDATION_BLUEPRINT", "SCORER_BLUEPRINT")
ENVELOPE_STATUSES = {"OK", "NEEDS_INPUT", "CONTRACT_ERROR", "BLOCKED"}
GOVERNANCE_SEVERITY = {"ALLOW": 0, "REVIEW": 1, "BLOCK": 2}


class ContractError(Exception):
    """A stable, fail-closed chain contract violation."""

    def __init__(self, code: str, stage: str, message: str, missing_fields: list[str] | None = None):
        super().__init__(message)
        self.code = code
        self.stage = stage
        self.message = message
        self.missing_fields = missing_fields or []

    def as_result(self) -> dict[str, Any]:
        return {
            "runtime_version": RUNTIME_VERSION,
            "runtime_status": "CONTRACT_ERROR",
            "error": {
                "error_code": self.code,
                "stage": self.stage,
                "message": self.message,
                "recoverable": False,
                "missing_fields": self.missing_fields,
            },
        }


def _require_object(value: Any, stage: str, field: str) -> dict[str, Any]:
    if not isinstance(value, dict) or not value:
        raise ContractError("FIELD_OBJECT_REQUIRED", stage, f"{field} must be a non-empty object.", [field])
    return value


def _require_list(value: Any, stage: str, field: str, *, nonempty: bool = False) -> list[Any]:
    if not isinstance(value, list) or (nonempty and not value):
        raise ContractError("FIELD_ARRAY_REQUIRED", stage, f"{field} must be an array.", [field])
    return value


def _require_string(value: Any, stage: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ContractError("FIELD_STRING_REQUIRED", stage, f"{field} must be a non-empty string.", [field])
    return value.strip()


def _require_bool(value: Any, stage: str, field: str) -> bool:
    if not isinstance(value, bool):
        raise ContractError("FIELD_BOOLEAN_REQUIRED", stage, f"{field} must be a boolean.", [field])
    return value


def _require_number(value: Any, stage: str, field: str) -> float | int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ContractError("FIELD_NUMBER_REQUIRED", stage, f"{field} must be a number.", [field])
    return value


def _required(mapping: dict[str, Any], fields: tuple[str, ...], stage: str) -> None:
    missing = [field for field in fields if field not in mapping]
    if missing:
        raise ContractError("REQUIRED_FIELD_MISSING", stage, "Required contract fields are missing.", missing)


def _validate_envelope(envelope: Any, expected_component: str) -> dict[str, Any]:
    stage = expected_component
    data = _require_object(envelope, stage, "envelope")
    fields = (
        "schema_version", "run_id", "request_id", "component", "component_version",
        "status", "timestamp_utc", "iteration", "payload",
    )
    _required(data, fields, stage)
    for field in ("schema_version", "run_id", "request_id", "component", "component_version", "timestamp_utc"):
        _require_string(data[field], stage, field)
    if data["component"] != expected_component:
        raise ContractError("COMPONENT_ORDER_INVALID", stage, f"Expected {expected_component}, got {data['component']}.")
    if data["status"] not in ENVELOPE_STATUSES:
        raise ContractError("STATUS_INVALID", stage, "Envelope status is invalid.")
    if isinstance(data["iteration"], bool) or not isinstance(data["iteration"], int) or data["iteration"] < 1:
        raise ContractError("ITERATION_INVALID", stage, "iteration must be a positive integer.")
    if not isinstance(data["payload"], dict):
        raise ContractError("PAYLOAD_OBJECT_REQUIRED", stage, "payload must be an object.", ["payload"])
    return data


def _validate_prompty(payload: dict[str, Any]) -> None:
    stage = "PROMPTY"
    prompt_spec = _require_object(payload.get("prompt_spec"), stage, "prompt_spec")
    _required(prompt_spec, ("context", "role", "task", "output_contract", "constraints", "success_criteria"), stage)
    for field in ("context", "role", "task"):
        _require_string(prompt_spec[field], stage, f"prompt_spec.{field}")
    _require_object(prompt_spec["output_contract"], stage, "prompt_spec.output_contract")
    _require_list(prompt_spec["constraints"], stage, "prompt_spec.constraints")
    _require_list(prompt_spec["success_criteria"], stage, "prompt_spec.success_criteria")
    questions = payload.get("unresolved_questions", [])
    if not isinstance(questions, list) or len(questions) > 2:
        raise ContractError("PROMPTY_QUESTION_LIMIT", stage, "unresolved_questions must contain at most two items.")


def _validate_axiom_elite(payload: dict[str, Any]) -> None:
    stage = "AXIOM_ELITE"
    _required(payload, ("candidate", "validation_profile", "risk_assessment", "audit_trace"), stage)
    candidate = _require_object(payload["candidate"], stage, "candidate")
    _required(candidate, ("content", "output_type"), stage)
    _require_string(candidate["output_type"], stage, "candidate.output_type")
    if not isinstance(candidate["content"], (str, dict, list)) or candidate["content"] in ("", {}, []):
        raise ContractError("CANDIDATE_CONTENT_INVALID", stage, "candidate.content is empty or invalid.")
    profile = _require_object(payload["validation_profile"], stage, "validation_profile")
    _required(profile, ("profile_id", "profile_version", "rules", "critical_rules"), stage)
    _require_string(profile["profile_id"], stage, "validation_profile.profile_id")
    _require_string(profile["profile_version"], stage, "validation_profile.profile_version")
    _require_list(profile["rules"], stage, "validation_profile.rules", nonempty=True)
    _require_list(profile["critical_rules"], stage, "validation_profile.critical_rules")
    risk = _require_object(payload["risk_assessment"], stage, "risk_assessment")
    _required(risk, ("model", "factors", "risk_score", "risk_band", "calibration_declared"), stage)
    if risk["model"] != "AXIOM_ELITE_V1_4_SIX_FACTORS":
        raise ContractError("RISK_MODEL_INVALID", stage, "Unexpected risk model.")
    _require_object(risk["factors"], stage, "risk_assessment.factors")
    risk_score = _require_number(risk["risk_score"], stage, "risk_assessment.risk_score")
    if not 0 <= risk_score <= 100:
        raise ContractError("RISK_SCORE_OUT_OF_RANGE", stage, "risk_score must be between 0 and 100.")
    if risk["risk_band"] not in {"MINIMAL", "FAIBLE", "MODERE", "ELEVE", "CRITIQUE"}:
        raise ContractError("RISK_BAND_INVALID", stage, "risk_band is invalid.")
    if risk["calibration_declared"] is not True:
        raise ContractError("CALIBRATION_DECLARATION_REQUIRED", stage, "calibration_declared must be true.")
    audit = _require_object(payload["audit_trace"], stage, "audit_trace")
    _required(audit, ("objective_respected", "constraints_respected", "structural_compliance", "drift_detected", "overall_coherence"), stage)
    for field in ("objective_respected", "constraints_respected", "structural_compliance", "drift_detected"):
        _require_bool(audit[field], stage, f"audit_trace.{field}")
    if audit["overall_coherence"] not in {"VALID", "PARTIAL", "INVALID"}:
        raise ContractError("COHERENCE_INVALID", stage, "overall_coherence is invalid.")


def _validate_validator(payload: dict[str, Any]) -> None:
    stage = "VALIDATION_BLUEPRINT"
    _required(payload, ("validator_status", "profile_id", "profile_version", "checks", "issues", "critical_issues", "summary"), stage)
    if payload["validator_status"] not in {"PASS", "FAIL"}:
        raise ContractError("VALIDATOR_STATUS_INVALID", stage, "validator_status must be PASS or FAIL.")
    _require_string(payload["profile_id"], stage, "profile_id")
    _require_string(payload["profile_version"], stage, "profile_version")
    _require_object(payload["checks"], stage, "checks")
    _require_list(payload["issues"], stage, "issues")
    _require_list(payload["critical_issues"], stage, "critical_issues")
    _require_string(payload["summary"], stage, "summary")


def _rating_band(total: float | int) -> str:
    if 45 <= total <= 50:
        return "excellent"
    if 40 <= total <= 44:
        return "good"
    if 32 <= total <= 39:
        return "regenerate"
    if 0 <= total <= 31:
        return "reject"
    raise ContractError("TOTAL_OUT_OF_RANGE", "SCORER_BLUEPRINT", "total must be between 0 and 50.")


def _validate_scorer(payload: dict[str, Any], content_policy: dict[str, Any]) -> None:
    stage = "SCORER_BLUEPRINT"
    fields = (
        "profile_id", "profile_version", "scores", "caps_applied", "total", "maximum",
        "rating_band", "score_rationale", "validator_status", "critical_issues",
        "credibility_red_flag", "recoverable_weakness",
    )
    _required(payload, fields, stage)
    _require_string(payload["profile_id"], stage, "profile_id")
    _require_string(payload["profile_version"], stage, "profile_version")
    scores = _require_object(payload["scores"], stage, "scores")
    dimensions = content_policy.get("dimensions")
    _require_object(dimensions, "CONTENT_POLICY", "dimensions")
    if set(scores) != set(dimensions):
        raise ContractError("SCORE_DIMENSIONS_MISMATCH", stage, "scores must contain exactly the policy dimensions.")
    for name, maximum in dimensions.items():
        score = _require_number(scores[name], stage, f"scores.{name}")
        if not 0 <= score <= maximum:
            raise ContractError("DIMENSION_SCORE_OUT_OF_RANGE", stage, f"Score for {name} is out of range.")
    total = _require_number(payload["total"], stage, "total")
    maximum = _require_number(payload["maximum"], stage, "maximum")
    expected_maximum = sum(dimensions.values())
    if maximum != expected_maximum or total != sum(scores.values()) or total > maximum:
        raise ContractError("SCORE_INVARIANT_FAILED", stage, "Score total or maximum is inconsistent with dimensions.")
    if payload["rating_band"] != _rating_band(total):
        raise ContractError("RATING_BAND_INVALID", stage, "rating_band does not match total.")
    _require_object(payload["score_rationale"], stage, "score_rationale")
    caps = _require_list(payload["caps_applied"], stage, "caps_applied")
    for index, cap in enumerate(caps):
        cap_data = _require_object(cap, stage, f"caps_applied[{index}]")
        _required(cap_data, ("cap_id", "source_rule_id", "dimension", "maximum"), stage)
        if cap_data["dimension"] == "total" or cap_data["dimension"] not in dimensions:
            raise ContractError("CAP_TARGET_INVALID", stage, "No cap may target total or an unknown dimension.")
        cap_maximum = _require_number(cap_data["maximum"], stage, "cap.maximum")
        if scores[cap_data["dimension"]] > cap_maximum:
            raise ContractError("CAP_NOT_APPLIED", stage, "A declared dimension cap is not respected.")
        _require_string(cap_data["source_rule_id"], stage, "cap.source_rule_id")
    if payload["validator_status"] not in {"PASS", "FAIL"}:
        raise ContractError("SCORER_VALIDATOR_STATUS_INVALID", stage, "validator_status is invalid.")
    _require_list(payload["critical_issues"], stage, "critical_issues")
    _require_bool(payload["credibility_red_flag"], stage, "credibility_red_flag")
    _require_bool(payload["recoverable_weakness"], stage, "recoverable_weakness")


def _load_policy(policy: Any, kind: str) -> dict[str, Any]:
    if not isinstance(policy, dict) or not policy:
        raise ContractError(f"{kind}_MISSING", "DECISION_ENGINE_BLUEPRINT", f"{kind.lower()} is required.")
    return policy


def _validate_cross_stage(stages: list[dict[str, Any]]) -> None:
    run_ids = {stage["run_id"] for stage in stages}
    request_ids = {stage["request_id"] for stage in stages}
    iterations = {stage["iteration"] for stage in stages}
    if len(run_ids) != 1 or len(request_ids) != 1 or len(iterations) != 1:
        raise ContractError("ENVELOPE_ID_MISMATCH", "CHAIN", "run_id, request_id and iteration must be propagated unchanged.")
    elite_profile = stages[1]["payload"]["validation_profile"]
    validator = stages[2]["payload"]
    scorer = stages[3]["payload"]
    pairs = {
        (elite_profile["profile_id"], elite_profile["profile_version"]),
        (validator["profile_id"], validator["profile_version"]),
        (scorer["profile_id"], scorer["profile_version"]),
    }
    if len(pairs) != 1:
        raise ContractError("PROFILE_MISMATCH", "CHAIN", "profile_id and profile_version do not match across stages.")
    if validator["validator_status"] != scorer["validator_status"]:
        raise ContractError("VALIDATOR_STATUS_MISMATCH", "CHAIN", "Scorer changed validator_status.")
    if validator["critical_issues"] != scorer["critical_issues"]:
        raise ContractError("CRITICAL_ISSUES_MISMATCH", "CHAIN", "Scorer changed critical_issues.")


def _content_decision(scorer: dict[str, Any]) -> tuple[str, list[str]]:
    total = scorer["total"]
    reasons: list[str] = []
    if scorer["critical_issues"]:
        reasons.append("POL-001")
    if 0 <= total <= 31:
        reasons.append("POL-002")
    if scorer["credibility_red_flag"] and not scorer["recoverable_weakness"]:
        reasons.append("POL-003")
    if reasons:
        return "REJECT", reasons
    if scorer["validator_status"] == "FAIL":
        reasons.append("POL-004")
    if 32 <= total <= 39:
        reasons.append("POL-005")
    if scorer["recoverable_weakness"]:
        reasons.append("POL-006")
    if reasons:
        return "REGENERATE", reasons
    if scorer["validator_status"] == "PASS" and not scorer["critical_issues"] and not scorer["credibility_red_flag"] and 40 <= total <= 50:
        return "ACCEPT", ["POL-007", "POL-008", "POL-009", "POL-010"]
    raise ContractError("CONTENT_POLICY_NOT_TOTAL", "DECISION_ENGINE_BLUEPRINT", "Valid scorer input reached no content decision.")


def _governance_decision(
    content_decision: str,
    scorer: dict[str, Any],
    policy: dict[str, Any],
    context: dict[str, Any],
) -> tuple[str, list[str], list[str]]:
    floor = policy.get("floor_by_content_decision", {}).get(content_decision)
    if floor not in GOVERNANCE_SEVERITY:
        raise ContractError("GOVERNANCE_FLOOR_INVALID", "DECISION_ENGINE_BLUEPRINT", "Governance floor is missing or invalid.")
    profile_id = scorer["profile_id"]
    profile_version = scorer["profile_version"]
    bindings = [
        item for item in policy.get("profile_bindings", [])
        if item.get("profile_id") == profile_id and profile_version in item.get("profile_versions", [])
    ]
    if len(bindings) != 1:
        raise ContractError("GOVERNANCE_PROFILE_BINDING_MISSING", "DECISION_ENGINE_BLUEPRINT", "No unique governance profile binding exists.")
    effective = dict(context)
    effective.update(bindings[0].get("forced_context", {}))
    effective["validator_status_FAIL"] = scorer["validator_status"] == "FAIL"
    effective["profil_version_ou_run_id_non_concordant"] = False
    verdict = floor
    triggered: list[str] = []
    unevaluable: list[str] = []
    for rule in policy.get("rules", []):
        rule_id = rule.get("id")
        condition_id = rule.get("condition_id")
        minimum = rule.get("minimum_verdict")
        if not all(isinstance(value, str) and value for value in (rule_id, condition_id, minimum)) or minimum not in GOVERNANCE_SEVERITY:
            raise ContractError("GOVERNANCE_RULE_INVALID", "DECISION_ENGINE_BLUEPRINT", "A governance rule is malformed.")
        value = effective.get(condition_id)
        if value is True:
            triggered.append(rule_id)
            if GOVERNANCE_SEVERITY[minimum] > GOVERNANCE_SEVERITY[verdict]:
                verdict = minimum
        elif value is not False:
            unevaluable.append(condition_id)
            if GOVERNANCE_SEVERITY[verdict] < GOVERNANCE_SEVERITY["REVIEW"]:
                verdict = "REVIEW"
    return verdict, triggered, unevaluable


def execute_chain(
    bundle: dict[str, Any],
    content_policy: dict[str, Any] | None,
    governance_policy: dict[str, Any] | None,
    governance_context: dict[str, Any] | None = None,
    *,
    timestamp_utc: str | None = None,
) -> dict[str, Any]:
    """Validate four recorded stage envelopes and compute the fifth stage."""
    try:
        content = _load_policy(content_policy, "CONTENT_POLICY")
        governance = _load_policy(governance_policy, "GOVERNANCE_POLICY")
        if not isinstance(bundle, dict):
            raise ContractError("BUNDLE_OBJECT_REQUIRED", "CHAIN", "bundle must be an object.")
        raw_stages = bundle.get("stages")
        if not isinstance(raw_stages, list) or len(raw_stages) != len(UPSTREAM_COMPONENTS):
            raise ContractError("STAGE_COUNT_INVALID", "CHAIN", "Exactly four upstream stage envelopes are required.")
        stages = [_validate_envelope(raw, component) for raw, component in zip(raw_stages, UPSTREAM_COMPONENTS)]
        iteration = stages[0]["iteration"]
        if iteration > 3:
            return {
                "runtime_version": RUNTIME_VERSION,
                "runtime_status": "STOPPED",
                "reason": "ITERATION_LIMIT_EXCEEDED",
                "governance_decision": "REVIEW",
                "publish_ready": False,
                "run_id": stages[0]["run_id"],
                "request_id": stages[0]["request_id"],
                "iteration": iteration,
            }
        non_ok = [stage for stage in stages if stage["status"] != "OK"]
        if non_ok:
            return {
                "runtime_version": RUNTIME_VERSION,
                "runtime_status": "STOPPED",
                "reason": f"UPSTREAM_{non_ok[0]['status']}",
                "stopped_at": non_ok[0]["component"],
                "run_id": stages[0]["run_id"],
                "request_id": stages[0]["request_id"],
                "iteration": iteration,
            }
        _validate_prompty(stages[0]["payload"])
        _validate_axiom_elite(stages[1]["payload"])
        _validate_validator(stages[2]["payload"])
        _validate_scorer(stages[3]["payload"], content)
        _validate_cross_stage(stages)
        if content.get("profile_id") != stages[3]["payload"]["profile_id"] or content.get("profile_version") != stages[3]["payload"]["profile_version"]:
            raise ContractError("CONTENT_PROFILE_MISMATCH", "DECISION_ENGINE_BLUEPRINT", "Content policy does not match scorer profile.")
        content_verdict, content_rules = _content_decision(stages[3]["payload"])
        governance_verdict, governance_rules, unevaluable = _governance_decision(
            content_verdict,
            stages[3]["payload"],
            governance,
            governance_context or {},
        )
        feedback = stages[2]["payload"]["issues"][:3] if content_verdict == "REGENERATE" else []
        decision_payload = {
            "content_decision": content_verdict,
            "content_rules_triggered": content_rules,
            "governance_decision": governance_verdict,
            "governance_rules_triggered": governance_rules,
            "unevaluable_governance_conditions": unevaluable,
            "reason": "Deterministic ordered content policy followed by governance severity floor and rules.",
            "regeneration_feedback": feedback,
            "publish_ready": governance_verdict == "ALLOW",
            "policy_id": content["policy_id"],
            "policy_version": content["policy_version"],
            "governance_policy_id": governance["policy_id"],
            "governance_policy_version": governance["policy_version"],
        }
        decision_envelope = {
            "schema_version": "0.3",
            "run_id": stages[0]["run_id"],
            "request_id": stages[0]["request_id"],
            "component": "DECISION_ENGINE_BLUEPRINT",
            "component_version": "1.0",
            "status": "OK",
            "timestamp_utc": timestamp_utc or utc_now(),
            "iteration": iteration,
            "payload": decision_payload,
        }
        return {
            "runtime_version": RUNTIME_VERSION,
            "runtime_status": "SUCCESS",
            "evidence_id": stable_run_id(stages, content, governance, governance_context or {}),
            "decision": decision_envelope,
        }
    except ContractError as exc:
        return exc.as_result()


def clone_bundle(bundle: dict[str, Any]) -> dict[str, Any]:
    """Return an isolated bundle for deterministic test variations."""
    return deepcopy(bundle)
