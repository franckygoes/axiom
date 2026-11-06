from __future__ import annotations

import copy
import math
from typing import Any, Dict, Iterable, List

from .errors import PromptyError


RISK_FACTORS = (
    "consequence",
    "ambiguity",
    "constraint_density",
    "domain_sensitivity",
    "irreversibility",
    "verification_difficulty",
)


def _object(value: Any, path: str) -> Dict[str, Any]:
    if not isinstance(value, dict):
        raise PromptyError("TYPE_ERROR", "Expected an object", path)
    return dict(value)


def _fields(value: Dict[str, Any], required: Iterable[str], path: str) -> None:
    expected = set(required)
    missing = sorted(expected - set(value))
    extra = sorted(set(value) - expected)
    if missing:
        raise PromptyError("MISSING_FIELD", "Required fields are missing", path, missing)
    if extra:
        raise PromptyError("UNKNOWN_FIELD", "Unknown fields are not allowed", path, extra)


def _string(value: Any, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PromptyError("VALUE_ERROR", "Expected a non-empty string", path)
    return value.strip()


def _boolean(value: Any, path: str) -> bool:
    if not isinstance(value, bool):
        raise PromptyError("TYPE_ERROR", "Expected a boolean", path)
    return value


def _list(value: Any, path: str) -> List[Any]:
    if not isinstance(value, list):
        raise PromptyError("TYPE_ERROR", "Expected an array", path)
    return list(value)


def _strings(value: Any, path: str, nonempty=False) -> List[str]:
    result = [_string(item, "%s[%d]" % (path, index)) for index, item in enumerate(_list(value, path))]
    if nonempty and not result:
        raise PromptyError("VALUE_ERROR", "Expected at least one item", path)
    if len(result) != len(set(result)):
        raise PromptyError("DUPLICATE_VALUE", "Duplicate values are not allowed", path)
    return result


def _json(value: Any, path: str, active=None) -> Any:
    active_ids = set() if active is None else active
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise PromptyError("JSON_VALUE_ERROR", "Non-finite values are forbidden", path)
        return value
    if isinstance(value, dict):
        marker = id(value)
        if marker in active_ids:
            raise PromptyError("JSON_VALUE_ERROR", "Cyclic objects are forbidden", path)
        active_ids.add(marker)
        result = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise PromptyError("JSON_VALUE_ERROR", "Object keys must be strings", path)
            result[key] = _json(item, "%s.%s" % (path, key), active_ids)
        active_ids.remove(marker)
        return result
    if isinstance(value, list):
        marker = id(value)
        if marker in active_ids:
            raise PromptyError("JSON_VALUE_ERROR", "Cyclic arrays are forbidden", path)
        active_ids.add(marker)
        result = [_json(item, "%s[%d]" % (path, index), active_ids) for index, item in enumerate(value)]
        active_ids.remove(marker)
        return result
    raise PromptyError("JSON_VALUE_ERROR", "Value is not JSON-compatible", path)


def _constraints(value: Any) -> List[Dict[str, str]]:
    result = []
    identifiers = set()
    for index, raw in enumerate(_list(value, "constraints")):
        path = "constraints[%d]" % index
        item = _object(raw, path)
        _fields(item, ("id", "kind", "text"), path)
        identifier = _string(item["id"], path + ".id")
        if identifier in identifiers:
            raise PromptyError("DUPLICATE_ID", "Constraint identifiers must be unique", path)
        identifiers.add(identifier)
        kind = _string(item["kind"], path + ".kind").lower()
        if kind not in {"hard", "soft", "style"}:
            raise PromptyError("ENUM_ERROR", "Unknown constraint kind", path + ".kind")
        result.append({"id": identifier, "kind": kind, "text": _string(item["text"], path + ".text")})
    return result


def _uncertainties(value: Any) -> List[Dict[str, Any]]:
    result = []
    identifiers = set()
    for index, raw in enumerate(_list(value, "uncertainties")):
        path = "uncertainties[%d]" % index
        item = _object(raw, path)
        _fields(item, ("id", "question", "blocking"), path)
        identifier = _string(item["id"], path + ".id")
        if identifier in identifiers:
            raise PromptyError("DUPLICATE_ID", "Uncertainty identifiers must be unique", path)
        identifiers.add(identifier)
        result.append({
            "id": identifier,
            "question": _string(item["question"], path + ".question"),
            "blocking": _boolean(item["blocking"], path + ".blocking"),
        })
    return result


def _risk_inputs(value: Any) -> Dict[str, Dict[str, Any]]:
    source = _object(value, "risk_inputs")
    if set(source) != set(RISK_FACTORS):
        raise PromptyError("RISK_FACTOR_SET_ERROR", "Exactly six AXIOM ELITE factors are required", "risk_inputs")
    result = {}
    for factor in RISK_FACTORS:
        path = "risk_inputs.%s" % factor
        item = _object(source[factor], path)
        _fields(item, ("rating", "rationale"), path)
        rating = item["rating"]
        if isinstance(rating, bool) or not isinstance(rating, int) or not 0 <= rating <= 5:
            raise PromptyError("RANGE_ERROR", "Risk rating must be an integer from 0 to 5", path + ".rating")
        result[factor] = {"rating": rating, "rationale": _string(item["rationale"], path + ".rationale")}
    return result


def _execution_context(value: Any) -> Dict[str, Any]:
    source = _object(value, "execution_context")
    fields = (
        "preferred_mode", "adaptive_justification", "requested_adaptation_level",
        "adaptation_required", "external_release", "automated_downstream",
        "formal_output", "human_gate_available",
    )
    _fields(source, fields, "execution_context")
    mode = _string(source["preferred_mode"], "execution_context.preferred_mode").upper()
    if mode not in {"AUTO", "STRICT", "ADAPTIVE"}:
        raise PromptyError("ENUM_ERROR", "Unknown preferred mode", "execution_context.preferred_mode")
    adaptation = _string(source["requested_adaptation_level"], "execution_context.requested_adaptation_level").upper()
    if adaptation not in {"A0", "A1", "A2", "A3", "A4"}:
        raise PromptyError("ENUM_ERROR", "Unknown adaptation level", "execution_context.requested_adaptation_level")
    justification = source["adaptive_justification"]
    if not isinstance(justification, str):
        raise PromptyError("TYPE_ERROR", "Expected a string", "execution_context.adaptive_justification")
    return {
        "preferred_mode": mode,
        "adaptive_justification": justification.strip(),
        "requested_adaptation_level": adaptation,
        "adaptation_required": _boolean(source["adaptation_required"], "execution_context.adaptation_required"),
        "external_release": _boolean(source["external_release"], "execution_context.external_release"),
        "automated_downstream": _boolean(source["automated_downstream"], "execution_context.automated_downstream"),
        "formal_output": _boolean(source["formal_output"], "execution_context.formal_output"),
        "human_gate_available": _boolean(source["human_gate_available"], "execution_context.human_gate_available"),
    }


def normalize_mission(document: Any) -> Dict[str, Any]:
    source = _object(document, "mission")
    fields = (
        "schema_version", "mission_id", "mission_profile", "case_id", "objective",
        "context", "constraints", "success_criteria", "expected_evidence",
        "uncertainties", "risk_inputs", "execution_context",
    )
    _fields(source, fields, "mission")
    if source["schema_version"] != "0.1":
        raise PromptyError("SCHEMA_VERSION_ERROR", "Unsupported mission schema", "schema_version")
    result = {
        "schema_version": "0.1",
        "mission_id": _string(source["mission_id"], "mission_id"),
        "mission_profile": _string(source["mission_profile"], "mission_profile"),
        "case_id": _string(source["case_id"], "case_id"),
        "objective": _string(source["objective"], "objective"),
        "context": _strings(source["context"], "context", nonempty=True),
        "constraints": _constraints(source["constraints"]),
        "success_criteria": _strings(source["success_criteria"], "success_criteria", nonempty=True),
        "expected_evidence": _strings(source["expected_evidence"], "expected_evidence"),
        "uncertainties": _uncertainties(source["uncertainties"]),
        "risk_inputs": _risk_inputs(source["risk_inputs"]),
        "execution_context": _execution_context(source["execution_context"]),
    }
    return copy.deepcopy(result)


def normalize_case(document: Any, expected_case_id: str) -> Dict[str, Any]:
    case_file = _object(document, "case_file")
    required = {"case_id", "signals", "hypotheses"}
    if set(case_file) != required:
        raise PromptyError("CASE_CONTRACT_ERROR", "Case file fields are invalid", "case_file")
    if _string(case_file["case_id"], "case_file.case_id") != expected_case_id:
        raise PromptyError("CASE_ID_MISMATCH", "Mission and case identifiers differ", "case_file.case_id")
    if not isinstance(case_file["signals"], list) or not isinstance(case_file["hypotheses"], list):
        raise PromptyError("CASE_CONTRACT_ERROR", "Signals and hypotheses must be arrays", "case_file")
    return _json(case_file, "case_file")
