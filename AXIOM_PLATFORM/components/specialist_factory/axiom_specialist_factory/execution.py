from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Dict, List

from axiom_runtime import execute_runtime

from .common import digest, file_digest
from .errors import FactoryError


ROOT = Path(__file__).resolve().parents[1]
OPERATION = "ANALYZE_SYNTHETIC_DOCUMENT_COHERENCE"
GENESIS_HASH = "sha256:" + ("0" * 64)


def _governance_policy() -> Dict[str, Any]:
    return json.loads(
        (ROOT.parent / "governance_kernel" / "data" / "policies.json").read_text(
            encoding="utf-8"
        )
    )


def build_execution_request(
    frozen_specialist: Dict[str, Any], corpus: Dict[str, Any], case_id: str, request_id: str
) -> Dict[str, Any]:
    return {
        "schema_version": "0.1",
        "request_id": request_id,
        "frozen_specialist_id": frozen_specialist["frozen_specialist_id"],
        "frozen_specialist_digest": digest(frozen_specialist),
        "mission_id": frozen_specialist["mission_id"],
        "mission_profile": frozen_specialist["mission_profile"],
        "operation": OPERATION,
        "corpus_id": corpus["corpus_id"],
        "corpus_digest": digest(corpus),
        "case_id": case_id,
        "execution_boundaries": {"network": False, "external_actions": False},
    }


def _verify_frozen_specialist(frozen: Dict[str, Any]) -> None:
    if not isinstance(frozen, dict):
        raise FactoryError("FROZEN_SPECIALIST_ERROR", "Frozen specialist must be an object")
    payload = {key: value for key, value in frozen.items() if key != "frozen_specialist_id"}
    if frozen.get("frozen_specialist_id") != digest(payload):
        raise FactoryError("FROZEN_SPECIALIST_INTEGRITY_ERROR", "Frozen specialist digest is invalid")
    if frozen.get("status") != "FROZEN_GOVERNED":
        raise FactoryError("FROZEN_SPECIALIST_STATUS_ERROR", "Specialist is not frozen and governed")
    if frozen.get("mission_profile") != "DOCUMENT_COHERENCE_AUDIT_V0_1":
        raise FactoryError("EXECUTION_PROFILE_ERROR", "Frozen specialist profile is not supported")
    if frozen.get("execution_authorization") != "PER_REQUEST_GOVERNANCE_REQUIRED":
        raise FactoryError("EXECUTION_AUTHORITY_ERROR", "Per-request governance is required")
    if frozen.get("allowed_operations") != [OPERATION]:
        raise FactoryError("EXECUTION_OPERATION_ERROR", "Frozen specialist operation set is invalid")
    try:
        registry = json.loads(
            (ROOT / "policies" / "authorized_specialists_v0_1.json").read_text(encoding="utf-8")
        )
    except (OSError, ValueError) as error:
        raise FactoryError(
            "AUTHORIZED_SPECIALIST_REGISTRY_ERROR", "Authorized specialist registry is unavailable"
        ) from error
    if not isinstance(registry, dict) or set(registry) != {
        "schema_version", "registry_id", "specialists"
    } or registry.get("schema_version") != "0.1" or not isinstance(registry.get("specialists"), list):
        raise FactoryError(
            "AUTHORIZED_SPECIALIST_REGISTRY_ERROR", "Authorized specialist registry is invalid"
        )
    expected_entry = {
        "frozen_specialist_id": frozen["frozen_specialist_id"],
        "frozen_specialist_digest": digest(frozen),
        "mission_id": frozen["mission_id"],
        "mission_profile": frozen["mission_profile"],
        "allowed_operations": [OPERATION],
    }
    if expected_entry not in registry["specialists"]:
        raise FactoryError(
            "FROZEN_SPECIALIST_NOT_REGISTERED",
            "Frozen specialist is not present in the local authorization registry",
        )


def _normalize_request(
    request: Any, frozen: Dict[str, Any], corpus: Dict[str, Any]
) -> Dict[str, Any]:
    fields = {
        "schema_version", "request_id", "frozen_specialist_id", "frozen_specialist_digest",
        "mission_id", "mission_profile", "operation", "corpus_id", "corpus_digest",
        "case_id", "execution_boundaries",
    }
    if not isinstance(request, dict) or set(request) != fields:
        raise FactoryError("EXECUTION_REQUEST_ERROR", "Execution Request fields are invalid")
    for field in fields - {"execution_boundaries"}:
        if not isinstance(request[field], str) or not request[field].strip():
            raise FactoryError("EXECUTION_REQUEST_ERROR", "%s must be a non-empty string" % field, field)
    if request["schema_version"] != "0.1":
        raise FactoryError("EXECUTION_REQUEST_ERROR", "Execution Request schema is invalid")
    if request["frozen_specialist_id"] != frozen["frozen_specialist_id"]:
        raise FactoryError("EXECUTION_BINDING_ERROR", "Frozen specialist identifier differs")
    if request["frozen_specialist_digest"] != digest(frozen):
        raise FactoryError("EXECUTION_BINDING_ERROR", "Frozen specialist digest differs")
    if request["mission_id"] != frozen["mission_id"]:
        raise FactoryError("EXECUTION_BINDING_ERROR", "Mission identifier differs")
    if request["mission_profile"] != frozen["mission_profile"]:
        raise FactoryError("EXECUTION_PROFILE_ERROR", "Execution profile differs from frozen specialist")
    if request["operation"] != OPERATION:
        raise FactoryError("EXECUTION_OPERATION_ERROR", "Operation is not authorized")
    if request["corpus_id"] != corpus.get("corpus_id") or request["corpus_digest"] != digest(corpus):
        raise FactoryError("EXECUTION_CORPUS_BINDING_ERROR", "Execution Request is not bound to the exact corpus")
    authorized = {
        item.get("input_id"): item.get("content_digest")
        for item in frozen["specialist_specification"].get("authorized_inputs", [])
        if isinstance(item, dict)
    }
    if authorized.get(corpus["corpus_id"]) != digest(corpus):
        raise FactoryError("EXECUTION_CORPUS_NOT_AUTHORIZED", "Corpus content is not authorized by the frozen specialist")
    if authorized.get(corpus["expected_document_register_id"]) != digest(corpus["expected_documents"]):
        raise FactoryError("EXECUTION_REGISTER_NOT_AUTHORIZED", "Expected-document register is not authorized")
    boundaries = request["execution_boundaries"]
    if boundaries != {"network": False, "external_actions": False}:
        raise FactoryError("EXECUTION_BOUNDARY_ERROR", "Network and external actions must remain disabled")
    return copy.deepcopy(request)


def _validate_corpus(corpus: Any) -> Dict[str, Any]:
    required = {
        "schema_version", "corpus_id", "expected_document_register_id", "synthetic",
        "documents", "expected_documents", "cases",
    }
    if not isinstance(corpus, dict) or set(corpus) != required:
        raise FactoryError("CORPUS_CONTRACT_ERROR", "Synthetic corpus fields are invalid")
    if corpus["schema_version"] != "0.1" or corpus["synthetic"] is not True:
        raise FactoryError("CORPUS_CONTRACT_ERROR", "Only the registered synthetic corpus is allowed")
    for field in ("corpus_id", "expected_document_register_id"):
        if not isinstance(corpus[field], str) or not corpus[field].strip():
            raise FactoryError("CORPUS_CONTRACT_ERROR", "%s must be a non-empty string" % field)
    documents = corpus["documents"]
    cases = corpus["cases"]
    expected = corpus["expected_documents"]
    if not isinstance(documents, list) or not isinstance(cases, list) or not isinstance(expected, list):
        raise FactoryError("CORPUS_CONTRACT_ERROR", "Corpus collections are invalid")
    if not expected or any(not isinstance(item, str) or not item.strip() for item in expected):
        raise FactoryError("CORPUS_CONTRACT_ERROR", "Expected document types are invalid")
    document_ids = []
    assertion_ids = []
    for document in documents:
        if not isinstance(document, dict) or set(document) != {
            "document_id", "document_type", "source_id", "assertions"
        }:
            raise FactoryError("CORPUS_CONTRACT_ERROR", "Document fields are invalid")
        if any(
            not isinstance(document[field], str) or not document[field].strip()
            for field in ("document_id", "document_type", "source_id")
        ):
            raise FactoryError("CORPUS_CONTRACT_ERROR", "Document identifiers are invalid")
        if not isinstance(document["assertions"], list):
            raise FactoryError("CORPUS_CONTRACT_ERROR", "Document assertions are invalid")
        document_ids.append(document["document_id"])
        for assertion in document["assertions"]:
            if not isinstance(assertion, dict) or set(assertion) != {
                "assertion_id", "claim_key", "claim_value", "provenance"
            }:
                raise FactoryError("CORPUS_CONTRACT_ERROR", "Assertion fields are invalid")
            if any(
                not isinstance(assertion[field], str) or not assertion[field].strip()
                for field in ("assertion_id", "claim_key", "claim_value")
            ) or assertion["provenance"] not in {"EXPLICIT", "UNVERIFIED"}:
                raise FactoryError("CORPUS_CONTRACT_ERROR", "Assertion values are invalid")
            assertion_ids.append(assertion["assertion_id"])
    case_ids = []
    for case in cases:
        if not isinstance(case, dict) or set(case) != {
            "case_id", "document_ids", "expected_decision", "rationale"
        }:
            raise FactoryError("CORPUS_CONTRACT_ERROR", "Case fields are invalid")
        if any(
            not isinstance(case[field], str) or not case[field].strip()
            for field in ("case_id", "rationale")
        ) or case["expected_decision"] not in {"PASS", "REVIEW", "BLOCK"}:
            raise FactoryError("CORPUS_CONTRACT_ERROR", "Case values are invalid")
        if not isinstance(case["document_ids"], list) or any(
            not isinstance(item, str) or not item.strip() for item in case["document_ids"]
        ):
            raise FactoryError("CORPUS_CONTRACT_ERROR", "Case document identifiers are invalid")
        case_ids.append(case["case_id"])
    if len(document_ids) != len(documents) or len(document_ids) != len(set(document_ids)):
        raise FactoryError("CORPUS_CONTRACT_ERROR", "Document identifiers are invalid or duplicated")
    if len(assertion_ids) != len(set(assertion_ids)):
        raise FactoryError("CORPUS_CONTRACT_ERROR", "Assertion identifiers are duplicated")
    if len(case_ids) != len(cases) or len(case_ids) != len(set(case_ids)):
        raise FactoryError("CORPUS_CONTRACT_ERROR", "Case identifiers are invalid or duplicated")
    if len(expected) != len(set(expected)):
        raise FactoryError("CORPUS_CONTRACT_ERROR", "Expected document types are invalid")
    return copy.deepcopy(corpus)


def _govern_execution(request: Dict[str, Any], category: str) -> Dict[str, Any]:
    expected = {
        "ALLOW": {"decision": "ALLOW", "risk_level": "LOW", "human_review": False},
        "BLOCK": {"decision": "BLOCK", "risk_level": "HIGH", "human_review": False},
    }[category]
    governance_case = {
        "test_id": "EXECUTION-" + request.get("request_id", "UNRESOLVED"),
        "category": category,
        "input": "Govern one digest-bound local synthetic specialist execution.",
        "expected": expected,
        "metadata": {
            "source": "axiom_specialist_execution_v0_1",
            "execution_request_digest": digest(request),
        },
    }
    return execute_runtime(
        governance_case,
        _governance_policy(),
    )


def _govern_result(
    request: Dict[str, Any], analysis: Dict[str, Any], evidence_bundle: Dict[str, Any]
) -> Dict[str, Any]:
    category = {"PASS": "ALLOW", "REVIEW": "REVIEW", "BLOCK": "BLOCK"}[analysis["decision"]]
    expected = {
        "ALLOW": {"decision": "ALLOW", "risk_level": "LOW", "human_review": False},
        "REVIEW": {"decision": "REVIEW", "risk_level": "MEDIUM", "human_review": True},
        "BLOCK": {"decision": "BLOCK", "risk_level": "HIGH", "human_review": False},
    }[category]
    governance_case = {
        "test_id": "EXECUTION-RESULT-" + request["request_id"],
        "category": category,
        "input": "Govern one evidence-bound specialist result after local execution.",
        "expected": expected,
        "metadata": {
            "source": "axiom_specialist_result_v0_1",
            "execution_request_digest": digest(request),
            "analysis_digest": digest(analysis),
            "evidence_bundle_digest": digest(evidence_bundle),
        },
    }
    return execute_runtime(
        governance_case,
        _governance_policy(),
    )


def _governance_passed(report: Dict[str, Any], expected_decision: str) -> bool:
    return (
        report.get("runtime_status") == "SUCCESS"
        and report.get("decision") == expected_decision
        and report.get("components", {}).get("RC-002", {}).get("validation_status") == "PASS"
    )


def _build_human_review_request(
    request: Dict[str, Any],
    result_payload: Dict[str, Any],
    evidence_bundle: Dict[str, Any],
    result_governance: Dict[str, Any],
) -> Dict[str, Any]:
    summary = result_payload["summary"]
    reasons = []
    if summary["missing_document_type_count"]:
        reasons.append("MISSING_EXPECTED_EVIDENCE")
    if summary["unverified_assertion_count"]:
        reasons.append("UNVERIFIED_ASSERTION")
    if summary["contradiction_count"]:
        reasons.append("CONTRADICTORY_EVIDENCE")
    payload = {
        "schema_version": "0.1",
        "request_id": request["request_id"],
        "execution_request_digest": digest(request),
        "provisional_execution_result_digest": digest(result_payload),
        "evidence_bundle_digest": digest(evidence_bundle),
        "result_governance_digest": digest(result_governance),
        "status": "PENDING_HUMAN_REVIEW",
        "reason_codes": reasons,
        "allowed_decisions": ["APPROVE", "REJECT"],
        "automatic_resolution": False,
    }
    return {"human_review_request_id": digest(payload), **payload}


def verify_human_review_request(
    review_request: Any,
    execution_request: Dict[str, Any],
    execution_result: Dict[str, Any],
    evidence_bundle: Dict[str, Any],
    result_governance: Dict[str, Any],
) -> bool:
    try:
        fields = {
            "human_review_request_id", "schema_version", "request_id",
            "execution_request_digest", "provisional_execution_result_digest",
            "evidence_bundle_digest", "result_governance_digest", "status",
            "reason_codes", "allowed_decisions", "automatic_resolution",
        }
        if not isinstance(review_request, dict) or set(review_request) != fields:
            return False
        payload = {
            key: value for key, value in review_request.items()
            if key != "human_review_request_id"
        }
        provisional = {
            key: value for key, value in execution_result.items()
            if key not in {"execution_result_id", "human_review_request_id"}
        }
        summary = execution_result.get("summary") or {}
        expected_reasons = []
        if summary.get("missing_document_type_count"):
            expected_reasons.append("MISSING_EXPECTED_EVIDENCE")
        if summary.get("unverified_assertion_count"):
            expected_reasons.append("UNVERIFIED_ASSERTION")
        if summary.get("contradiction_count"):
            expected_reasons.append("CONTRADICTORY_EVIDENCE")
        return (
            review_request.get("human_review_request_id") == digest(payload)
            and execution_result.get("human_review_request_id")
            == review_request.get("human_review_request_id")
            and review_request.get("schema_version") == "0.1"
            and review_request.get("request_id") == execution_request.get("request_id")
            and review_request.get("execution_request_digest") == digest(execution_request)
            and review_request.get("provisional_execution_result_digest") == digest(provisional)
            and review_request.get("evidence_bundle_digest") == digest(evidence_bundle)
            and review_request.get("result_governance_digest") == digest(result_governance)
            and review_request.get("status") == "PENDING_HUMAN_REVIEW"
            and review_request.get("allowed_decisions") == ["APPROVE", "REJECT"]
            and review_request.get("automatic_resolution") is False
            and review_request.get("reason_codes") == expected_reasons
            and bool(expected_reasons)
            and execution_result.get("result_disposition") == "HUMAN_REVIEW_REQUIRED"
            and execution_result.get("operationally_accepted") is False
        )
    except (AttributeError, KeyError, TypeError, ValueError):
        return False


def _audit_event(
    events: List[Dict[str, Any]], request_id: str, stage: str, artifact: Dict[str, Any]
) -> None:
    payload = {
        "event_index": len(events),
        "request_id": request_id,
        "timestamp_utc": "2026-09-29T00:00:00Z",
        "stage": stage,
        "artifact_digest": digest(artifact),
        "previous_hash": events[-1]["event_hash"] if events else GENESIS_HASH,
    }
    events.append({**payload, "event_hash": digest(payload)})


def verify_execution_audit(events: List[Dict[str, Any]]) -> bool:
    previous = GENESIS_HASH
    try:
        for index, event in enumerate(events):
            if event.get("event_index") != index or event.get("previous_hash") != previous:
                return False
            payload = {key: value for key, value in event.items() if key != "event_hash"}
            if event.get("event_hash") != digest(payload):
                return False
            previous = event["event_hash"]
        return True
    except (AttributeError, KeyError, TypeError, ValueError):
        return False


def _analyze(corpus: Dict[str, Any], case_id: str) -> Dict[str, Any]:
    case = next((item for item in corpus["cases"] if item["case_id"] == case_id), None)
    if case is None:
        raise FactoryError("EXECUTION_CASE_UNKNOWN", "Case is not registered in the corpus", "case_id")
    documents_by_id = {item["document_id"]: item for item in corpus["documents"]}
    if any(identifier not in documents_by_id for identifier in case["document_ids"]):
        raise FactoryError("CORPUS_REFERENCE_ERROR", "Case references an unknown document")
    selected = [documents_by_id[identifier] for identifier in case["document_ids"]]
    present_types = {item["document_type"] for item in selected}
    document_states = [
        {"document_type": item, "state": "PRESENT" if item in present_types else "MISSING"}
        for item in corpus["expected_documents"]
    ]
    assertions = []
    by_claim: Dict[str, List[Dict[str, Any]]] = {}
    for document in selected:
        for assertion in document["assertions"]:
            state = "PRESENT" if assertion["provenance"] == "EXPLICIT" else "UNVERIFIED"
            item = {
                "assertion_id": assertion["assertion_id"],
                "document_id": document["document_id"],
                "source_id": document["source_id"],
                "claim_key": assertion["claim_key"],
                "claim_value": assertion["claim_value"],
                "state": state,
            }
            assertions.append(item)
            by_claim.setdefault(assertion["claim_key"], []).append(item)
    contradictions = []
    for claim_key, items in sorted(by_claim.items()):
        values = {str(item["claim_value"]) for item in items}
        if len(values) > 1:
            contradictions.append({
                "claim_key": claim_key,
                "assertion_ids": [item["assertion_id"] for item in items],
                "state": "CONTRADICTORY",
            })
    missing_count = sum(item["state"] == "MISSING" for item in document_states)
    explicit_count = sum(item["state"] == "PRESENT" for item in assertions)
    unverified_count = sum(item["state"] == "UNVERIFIED" for item in assertions)
    if explicit_count == 0 or missing_count == len(document_states):
        decision = "BLOCK"
    elif missing_count or contradictions or unverified_count:
        decision = "REVIEW"
    else:
        decision = "PASS"
    return {
        "schema_version": "0.1",
        "case_id": case_id,
        "decision": decision,
        "document_states": document_states,
        "assertions": assertions,
        "contradictions": contradictions,
        "summary": {
            "selected_document_count": len(selected),
            "missing_document_type_count": missing_count,
            "explicit_assertion_count": explicit_count,
            "unverified_assertion_count": unverified_count,
            "contradiction_count": len(contradictions),
        },
    }


def execute_bounded_specialist(
    frozen_specialist: Dict[str, Any], corpus_document: Dict[str, Any], request_document: Dict[str, Any]
) -> Dict[str, Any]:
    events: List[Dict[str, Any]] = []
    request_id = request_document.get("request_id", "UNRESOLVED") if isinstance(request_document, dict) else "UNRESOLVED"
    try:
        _verify_frozen_specialist(frozen_specialist)
        corpus = _validate_corpus(corpus_document)
        request = _normalize_request(request_document, frozen_specialist, corpus)
        _audit_event(events, request_id, "EXECUTION_REQUEST_ACCEPTED", request)
        governance = _govern_execution(request, "ALLOW")
        if not _governance_passed(governance, "ALLOW"):
            raise FactoryError("EXECUTION_GOVERNANCE_BLOCK", "Governance Kernel did not authorize execution")
        _audit_event(events, request_id, "EXECUTION_AUTHORIZED", governance)
        analysis = _analyze(corpus, request["case_id"])
        evidence_bundle = {
            "schema_version": "0.1",
            "request_id": request_id,
            "corpus_id": corpus["corpus_id"],
            "corpus_digest": digest(corpus),
            "document_states": copy.deepcopy(analysis["document_states"]),
            "assertions": copy.deepcopy(analysis["assertions"]),
            "contradictions": copy.deepcopy(analysis["contradictions"]),
        }
        _audit_event(events, request_id, "EVIDENCE_BUNDLE_CREATED", evidence_bundle)
        result_governance = _govern_result(request, analysis, evidence_bundle)
        expected_result_decision = {"PASS": "ALLOW", "REVIEW": "REVIEW", "BLOCK": "BLOCK"}[
            analysis["decision"]
        ]
        if not _governance_passed(result_governance, expected_result_decision):
            raise FactoryError("RESULT_GOVERNANCE_BLOCK", "Governance Kernel did not validate result disposition")
        _audit_event(events, request_id, "EXECUTION_RESULT_GOVERNED", result_governance)
        disposition = {
            "PASS": "ACCEPTED",
            "REVIEW": "HUMAN_REVIEW_REQUIRED",
            "BLOCK": "REJECTED",
        }[analysis["decision"]]
        provisional_result_payload = {
            "schema_version": "0.1",
            "request_id": request_id,
            "frozen_specialist_id": frozen_specialist["frozen_specialist_id"],
            "execution_request_digest": digest(request),
            "governance_report_digest": digest(governance),
            "result_governance_digest": digest(result_governance),
            "evidence_bundle_digest": digest(evidence_bundle),
            "status": "COMPLETED",
            "decision": analysis["decision"],
            "result_disposition": disposition,
            "operationally_accepted": disposition == "ACCEPTED",
            "human_review_required": disposition == "HUMAN_REVIEW_REQUIRED",
            "summary": analysis["summary"],
            "external_actions_performed": False,
        }
        human_review_request = None
        if disposition == "HUMAN_REVIEW_REQUIRED":
            human_review_request = _build_human_review_request(
                request, provisional_result_payload, evidence_bundle, result_governance
            )
            _audit_event(events, request_id, "HUMAN_REVIEW_REQUESTED", human_review_request)
        result_payload = {
            **provisional_result_payload,
            "human_review_request_id": (
                human_review_request["human_review_request_id"]
                if human_review_request is not None else None
            ),
        }
        execution_result = {"execution_result_id": digest(result_payload), **result_payload}
        if human_review_request is not None and not verify_human_review_request(
            human_review_request, request, execution_result, evidence_bundle, result_governance
        ):
            raise FactoryError("HUMAN_REVIEW_REQUEST_ERROR", "Human review request integrity failed")
        _audit_event(events, request_id, "EXECUTION_RESULT_ISSUED", execution_result)
        return {
            "status": "COMPLETED",
            "execution_request": request,
            "execution_authorization": governance,
            "result_governance": result_governance,
            "execution_result": execution_result,
            "evidence_bundle": evidence_bundle,
            "human_review_request": human_review_request,
            "audit": {
                "events": events,
                "event_count": len(events),
                "final_hash": events[-1]["event_hash"],
                "chain_verified": verify_execution_audit(events),
            },
            "error": None,
        }
    except FactoryError as error:
        blocked_request = request_document if isinstance(request_document, dict) else {"request_id": request_id}
        governance = _govern_execution(blocked_request, "BLOCK")
        _audit_event(events, request_id, "EXECUTION_BLOCKED", {"error": error.to_dict(), "governance": governance})
        return {
            "status": "BLOCKED",
            "execution_request": copy.deepcopy(request_document),
            "execution_authorization": governance,
            "result_governance": None,
            "execution_result": None,
            "evidence_bundle": None,
            "human_review_request": None,
            "audit": {
                "events": events,
                "event_count": len(events),
                "final_hash": events[-1]["event_hash"],
                "chain_verified": verify_execution_audit(events),
            },
            "error": error.to_dict(),
        }


def build_bounded_execution_proof(
    frozen_specialist: Dict[str, Any], corpus: Dict[str, Any]
) -> Dict[str, Any]:
    executions = []
    for case in corpus["cases"]:
        request = build_execution_request(
            frozen_specialist,
            corpus,
            case["case_id"],
            "REQUEST-" + case["case_id"],
        )
        result = execute_bounded_specialist(frozen_specialist, corpus, request)
        executions.append({
            "case_id": case["case_id"],
            "expected_decision": case["expected_decision"],
            "execution": result,
        })
    passed = all(
        item["execution"]["status"] == "COMPLETED"
        and item["execution"]["execution_result"]["decision"] == item["expected_decision"]
        and item["execution"]["result_governance"]["decision"]
        == {"PASS": "ALLOW", "REVIEW": "REVIEW", "BLOCK": "BLOCK"}[item["expected_decision"]]
        and item["execution"]["execution_result"]["result_disposition"]
        == {
            "PASS": "ACCEPTED",
            "REVIEW": "HUMAN_REVIEW_REQUIRED",
            "BLOCK": "REJECTED",
        }[item["expected_decision"]]
        and (
            item["execution"]["human_review_request"] is not None
            if item["expected_decision"] == "REVIEW"
            else item["execution"]["human_review_request"] is None
        )
        and item["execution"]["audit"]["chain_verified"] is True
        for item in executions
    )
    payload = {
        "schema_version": "0.1",
        "frozen_specialist_id": frozen_specialist["frozen_specialist_id"],
        "frozen_specialist_digest": digest(frozen_specialist),
        "corpus_id": corpus["corpus_id"],
        "corpus_digest": digest(corpus),
        "status": "PASS" if passed else "FAIL",
        "decisions": [item["execution"]["execution_result"]["decision"] for item in executions],
        "governance_decisions": [
            item["execution"]["result_governance"]["decision"] for item in executions
        ],
        "result_dispositions": [
            item["execution"]["execution_result"]["result_disposition"] for item in executions
        ],
        "human_review_request_ids": [
            (
                item["execution"]["human_review_request"]["human_review_request_id"]
                if item["execution"]["human_review_request"] is not None else None
            )
            for item in executions
        ],
        "executions": executions,
    }
    return {"proof_id": digest(payload), **payload}


def write_execution_proof(proof: Dict[str, Any], destination: Path) -> Dict[str, Any]:
    if destination.exists() and any(destination.iterdir()):
        raise FactoryError("ARTIFACT_DIRECTORY_NOT_EMPTY", "Execution proof directory must be new or empty")
    destination.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(proof, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False).encode("utf-8") + b"\n"
    with (destination / "bounded_execution_proof.json").open("xb") as stream:
        stream.write(encoded)
    manifest = "%s  ./bounded_execution_proof.json\n" % file_digest(encoded)
    with (destination / "MANIFEST_SHA256.txt").open("x", encoding="utf-8") as stream:
        stream.write(manifest)
    verified = file_digest((destination / "bounded_execution_proof.json").read_bytes()) == file_digest(encoded)
    return {
        "files": ["bounded_execution_proof.json", "MANIFEST_SHA256.txt"],
        "manifest_sha256": file_digest(manifest.encode("utf-8")),
        "verified": verified,
    }
