"""Validation and normalization of the AXIOM Prompt Contract."""

from __future__ import annotations

import math
from typing import Any, Dict, Iterable, List, Mapping

from .constants import ADAPTATION_RANK, INPUT_SCHEMA_VERSION, RISK_WEIGHTS
from .errors import ContractError


TRACE_LEVELS = {"MINIMAL", "STANDARD", "DETAILED"}
CONSTRAINT_KINDS = {"hard", "soft", "style"}
CONFLICT_SEVERITIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
MODE_VALUES = {"AUTO", "STRICT", "ADAPTIVE"}


def _enforce_fields(source: Mapping[str, Any], required: Iterable[str], allowed: Iterable[str], path: str) -> None:
    required_set = set(required)
    allowed_set = set(allowed)
    missing = sorted(required_set - set(source))
    extra = sorted(set(source) - allowed_set)
    if missing:
        raise ContractError("MISSING_FIELD", "Required fields are missing", path, missing)
    if extra:
        raise ContractError("UNKNOWN_FIELD", "Unknown fields are not allowed", path, extra)


def _require_mapping(value: Any, path: str) -> Dict[str, Any]:
    if not isinstance(value, Mapping):
        raise ContractError("TYPE_ERROR", "Expected an object", path)
    return dict(value)


def _require_list(value: Any, path: str) -> List[Any]:
    if not isinstance(value, list):
        raise ContractError("TYPE_ERROR", "Expected an array", path)
    return list(value)


def _require_string(value: Any, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ContractError("VALUE_ERROR", "Expected a non-empty string", path)
    return value.strip()


def _optional_string(value: Any, path: str, default: str = "") -> str:
    if value is None:
        return default
    if not isinstance(value, str):
        raise ContractError("TYPE_ERROR", "Expected a string", path)
    return value.strip()


def _require_bool(value: Any, path: str) -> bool:
    if not isinstance(value, bool):
        raise ContractError("TYPE_ERROR", "Expected a boolean", path)
    return value


def _normalize_json_value(value: Any, path: str, active: Any = None) -> Any:
    """Return a detached JSON-compatible value or fail with a contract error."""

    active_ids = set() if active is None else active
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ContractError("JSON_VALUE_ERROR", "Non-finite numbers are not valid JSON", path)
        return value
    if isinstance(value, Mapping):
        marker = id(value)
        if marker in active_ids:
            raise ContractError("JSON_VALUE_ERROR", "Cyclic objects are not valid JSON", path)
        active_ids.add(marker)
        normalized: Dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                active_ids.remove(marker)
                raise ContractError("JSON_VALUE_ERROR", "JSON object keys must be strings", path)
            normalized[key] = _normalize_json_value(item, "%s.%s" % (path, key), active_ids)
        active_ids.remove(marker)
        return normalized
    if isinstance(value, list):
        marker = id(value)
        if marker in active_ids:
            raise ContractError("JSON_VALUE_ERROR", "Cyclic arrays are not valid JSON", path)
        active_ids.add(marker)
        normalized_list = [
            _normalize_json_value(item, "%s[%d]" % (path, index), active_ids)
            for index, item in enumerate(value)
        ]
        active_ids.remove(marker)
        return normalized_list
    raise ContractError("JSON_VALUE_ERROR", "Value is not compatible with JSON", path)


def _string_list(value: Any, path: str, allow_empty: bool = True) -> List[str]:
    items = _require_list(value, path)
    normalized = [_require_string(item, "%s[%d]" % (path, index)) for index, item in enumerate(items)]
    if not allow_empty and not normalized:
        raise ContractError("VALUE_ERROR", "Expected at least one item", path)
    if len(normalized) != len(set(normalized)):
        raise ContractError("DUPLICATE_VALUE", "Duplicate values are not allowed", path)
    return normalized


def _normalize_constraints(value: Any) -> List[Dict[str, str]]:
    items = _require_list(value, "prompt_contract.constraints")
    normalized: List[Dict[str, str]] = []
    identifiers = set()
    for index, raw in enumerate(items):
        path = "prompt_contract.constraints[%d]" % index
        item = _require_mapping(raw, path)
        _enforce_fields(item, {"id", "kind", "text"}, {"id", "kind", "text"}, path)
        identifier = _require_string(item.get("id"), path + ".id")
        kind = _require_string(item.get("kind"), path + ".kind").lower()
        text = _require_string(item.get("text"), path + ".text")
        if kind not in CONSTRAINT_KINDS:
            raise ContractError("ENUM_ERROR", "Unknown constraint kind", path + ".kind")
        if identifier in identifiers:
            raise ContractError("DUPLICATE_ID", "Constraint identifiers must be unique", path + ".id")
        identifiers.add(identifier)
        normalized.append({"id": identifier, "kind": kind, "text": text})
    return normalized


def _normalize_uncertainties(value: Any) -> List[Dict[str, Any]]:
    items = _require_list(value, "prompt_contract.uncertainties")
    normalized: List[Dict[str, Any]] = []
    identifiers = set()
    for index, raw in enumerate(items):
        path = "prompt_contract.uncertainties[%d]" % index
        item = _require_mapping(raw, path)
        _enforce_fields(item, {"id", "text", "blocking"}, {"id", "text", "blocking"}, path)
        identifier = _require_string(item.get("id"), path + ".id")
        if identifier in identifiers:
            raise ContractError("DUPLICATE_ID", "Uncertainty identifiers must be unique", path + ".id")
        identifiers.add(identifier)
        normalized.append(
            {
                "id": identifier,
                "text": _require_string(item.get("text"), path + ".text"),
                "blocking": _require_bool(item.get("blocking"), path + ".blocking"),
            }
        )
    return normalized


def _normalize_conflicts(value: Any, constraint_ids: Iterable[str]) -> List[Dict[str, Any]]:
    items = _require_list(value, "prompt_contract.declared_conflicts")
    known = set(constraint_ids)
    normalized: List[Dict[str, Any]] = []
    identifiers = set()
    for index, raw in enumerate(items):
        path = "prompt_contract.declared_conflicts[%d]" % index
        item = _require_mapping(raw, path)
        _enforce_fields(
            item,
            {"id", "constraint_ids", "severity", "description"},
            {"id", "constraint_ids", "severity", "description"},
            path,
        )
        identifier = _require_string(item.get("id"), path + ".id")
        if identifier in identifiers:
            raise ContractError("DUPLICATE_ID", "Conflict identifiers must be unique", path + ".id")
        identifiers.add(identifier)
        related = _string_list(item.get("constraint_ids", []), path + ".constraint_ids", allow_empty=False)
        unknown = sorted(set(related) - known)
        if unknown:
            raise ContractError("REFERENCE_ERROR", "Conflict refers to unknown constraints", path, unknown)
        severity = _require_string(item.get("severity"), path + ".severity").upper()
        if severity not in CONFLICT_SEVERITIES:
            raise ContractError("ENUM_ERROR", "Unknown conflict severity", path + ".severity")
        normalized.append(
            {
                "id": identifier,
                "constraint_ids": related,
                "severity": severity,
                "description": _require_string(item.get("description"), path + ".description"),
            }
        )
    return normalized


def _normalize_risk_inputs(value: Any) -> Dict[str, Dict[str, Any]]:
    source = _require_mapping(value, "risk_inputs")
    missing = sorted(set(RISK_WEIGHTS) - set(source))
    extra = sorted(set(source) - set(RISK_WEIGHTS))
    if missing or extra:
        raise ContractError(
            "RISK_FACTOR_SET_ERROR",
            "Risk input must contain exactly the six AXIOM ELITE v1.4 factors",
            "risk_inputs",
            ["missing=%s" % missing, "extra=%s" % extra],
        )
    normalized: Dict[str, Dict[str, Any]] = {}
    for factor in RISK_WEIGHTS:
        path = "risk_inputs.%s" % factor
        item = _require_mapping(source[factor], path)
        _enforce_fields(item, {"rating", "rationale"}, {"rating", "rationale"}, path)
        rating = item.get("rating")
        if isinstance(rating, bool) or not isinstance(rating, int) or not 0 <= rating <= 5:
            raise ContractError("RANGE_ERROR", "Risk rating must be an integer from 0 to 5", path + ".rating")
        normalized[factor] = {
            "rating": rating,
            "rationale": _require_string(item.get("rationale"), path + ".rationale"),
        }
    return normalized


def _normalize_execution_context(value: Any) -> Dict[str, Any]:
    source = _require_mapping(value, "execution_context")
    fields = {
        "preferred_mode",
        "adaptive_justification",
        "requested_adaptation_level",
        "adaptation_required",
        "external_release",
        "automated_downstream",
        "formal_output",
        "human_gate_available",
    }
    _enforce_fields(source, fields, fields, "execution_context")
    preferred_mode = _require_string(source.get("preferred_mode"), "execution_context.preferred_mode").upper()
    if preferred_mode not in MODE_VALUES:
        raise ContractError("ENUM_ERROR", "Unknown preferred mode", "execution_context.preferred_mode")
    adaptation = _require_string(
        source.get("requested_adaptation_level"),
        "execution_context.requested_adaptation_level",
    ).upper()
    if adaptation not in ADAPTATION_RANK:
        raise ContractError(
            "ENUM_ERROR", "Unknown requested adaptation level", "execution_context.requested_adaptation_level"
        )
    return {
        "preferred_mode": preferred_mode,
        "adaptive_justification": _optional_string(
            source.get("adaptive_justification"), "execution_context.adaptive_justification"
        ),
        "requested_adaptation_level": adaptation,
        "adaptation_required": _require_bool(
            source.get("adaptation_required"), "execution_context.adaptation_required"
        ),
        "external_release": _require_bool(source.get("external_release"), "execution_context.external_release"),
        "automated_downstream": _require_bool(
            source.get("automated_downstream"), "execution_context.automated_downstream"
        ),
        "formal_output": _require_bool(source.get("formal_output"), "execution_context.formal_output"),
        "human_gate_available": _require_bool(
            source.get("human_gate_available"), "execution_context.human_gate_available"
        ),
    }


def normalize_input(document: Any) -> Dict[str, Any]:
    """Validate and return a canonical copy of a Prompt Kernel input."""

    root = _require_mapping(document, "$input")
    root_fields = {"schema_version", "request_id", "prompt_contract", "risk_inputs", "execution_context"}
    _enforce_fields(root, root_fields, root_fields, "$input")
    schema_version = _require_string(root.get("schema_version"), "schema_version")
    if schema_version != INPUT_SCHEMA_VERSION:
        raise ContractError("SCHEMA_VERSION_ERROR", "Unsupported input schema version", "schema_version")
    request_id = _require_string(root.get("request_id"), "request_id")
    prompt = _require_mapping(root.get("prompt_contract"), "prompt_contract")
    prompt_fields = {
        "context",
        "role",
        "task",
        "task_type",
        "subobjectives",
        "output_contract",
        "constraints",
        "success_criteria",
        "uncertainties",
        "declared_conflicts",
        "allowed_actions",
        "forbidden_actions",
        "stop_conditions",
        "verification_requirements",
        "escalation_rules",
        "expected_evidence",
        "trace_level",
    }
    _enforce_fields(prompt, prompt_fields, prompt_fields, "prompt_contract")
    constraints = _normalize_constraints(prompt.get("constraints", []))
    output_contract = _require_mapping(prompt.get("output_contract"), "prompt_contract.output_contract")
    if not output_contract:
        raise ContractError("VALUE_ERROR", "Output contract cannot be empty", "prompt_contract.output_contract")

    normalized_prompt = {
        "context": _require_string(prompt.get("context"), "prompt_contract.context"),
        "role": _require_string(prompt.get("role"), "prompt_contract.role"),
        "task": _require_string(prompt.get("task"), "prompt_contract.task"),
        "task_type": _require_string(prompt.get("task_type"), "prompt_contract.task_type"),
        "subobjectives": _string_list(prompt.get("subobjectives"), "prompt_contract.subobjectives"),
        "output_contract": _normalize_json_value(output_contract, "prompt_contract.output_contract"),
        "constraints": constraints,
        "success_criteria": _string_list(
            prompt.get("success_criteria"), "prompt_contract.success_criteria", allow_empty=False
        ),
        "uncertainties": _normalize_uncertainties(prompt.get("uncertainties")),
        "declared_conflicts": _normalize_conflicts(
            prompt.get("declared_conflicts"), [item["id"] for item in constraints]
        ),
        "allowed_actions": _string_list(
            prompt.get("allowed_actions"), "prompt_contract.allowed_actions", allow_empty=False
        ),
        "forbidden_actions": _string_list(
            prompt.get("forbidden_actions"), "prompt_contract.forbidden_actions"
        ),
        "stop_conditions": _string_list(
            prompt.get("stop_conditions"), "prompt_contract.stop_conditions", allow_empty=False
        ),
        "verification_requirements": _string_list(
            prompt.get("verification_requirements"),
            "prompt_contract.verification_requirements",
            allow_empty=False,
        ),
        "escalation_rules": _string_list(
            prompt.get("escalation_rules"), "prompt_contract.escalation_rules", allow_empty=False
        ),
        "expected_evidence": _string_list(
            prompt.get("expected_evidence"), "prompt_contract.expected_evidence"
        ),
        "trace_level": _require_string(
            prompt.get("trace_level"), "prompt_contract.trace_level"
        ).upper(),
    }
    if normalized_prompt["trace_level"] not in TRACE_LEVELS:
        raise ContractError("ENUM_ERROR", "Unknown trace level", "prompt_contract.trace_level")

    overlap = sorted(set(normalized_prompt["allowed_actions"]) & set(normalized_prompt["forbidden_actions"]))
    if overlap:
        raise ContractError(
            "ACTION_POLICY_CONFLICT",
            "Actions cannot be both allowed and forbidden",
            "prompt_contract",
            overlap,
        )

    return {
        "schema_version": schema_version,
        "request_id": request_id,
        "prompt_contract": normalized_prompt,
        "risk_inputs": _normalize_risk_inputs(root.get("risk_inputs")),
        "execution_context": _normalize_execution_context(root.get("execution_context")),
    }
