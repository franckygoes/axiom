"""
SUP-001 — Policy Loader

AXIOM Validation Runtime v1.0

The Policy Loader is responsible for loading, checking and exposing
predefined AXIOM governance policies before they are passed to the
Validation Engine.

This component must remain deterministic, traceable and fail-closed.
It must not evaluate test cases, produce validation verdicts,
modify policies, create policies, call external tools, call APIs or
perform LLM inference.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


POLICY_LOADER_SUCCESS = "SUCCESS"
POLICY_LOADER_FAIL = "FAIL"
ERROR_STAGE = "POLICY_LOADER"


class PolicyLoaderError(Exception):
    """Raised when the Policy Loader cannot produce a valid policy set."""


def build_policy_loader_trace(
    event: str,
    status: str,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Build a deterministic policy loader trace entry.

    Args:
        event: Name of the policy loader event.
        status: Event status.
        details: Optional event details.

    Returns:
        A structured trace entry.
    """
    return {
        "event": event,
        "status": status,
        "details": details or {},
    }


def build_policy_loader_error(
    error_code: str,
    error_message: str,
    trace: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Build a fail-closed policy loader error response.

    Args:
        error_code: Stable policy loader error code.
        error_message: Human-readable policy loader error message.
        trace: Policy loader trace entries.

    Returns:
        A structured policy loader failure object.
    """
    return {
        "policy_loader_status": POLICY_LOADER_FAIL,
        "error": {
            "error_code": error_code,
            "error_message": error_message,
            "error_stage": ERROR_STAGE,
        },
        "policy_loader_trace": trace,
    }


def load_json_policy_source(
    policy_source: str | Path | dict[str, Any],
) -> tuple[dict[str, Any] | None, list[dict[str, Any]], dict[str, Any] | None]:
    """
    Load an authorized policy source.

    Authorized inputs:
    - JSON file path;
    - serialized JSON string;
    - already loaded JSON object.

    Args:
        policy_source: Policy source to load.

    Returns:
        A tuple containing:
        - loaded policy object or None;
        - policy loader trace;
        - policy loader error object or None.
    """
    trace: list[dict[str, Any]] = []

    trace.append(
        build_policy_loader_trace(
            event="policy_source_received",
            status="SUCCESS",
            details={"input_type": type(policy_source).__name__},
        )
    )

    if isinstance(policy_source, dict):
        trace.append(
            build_policy_loader_trace(
                event="policy_object_loaded",
                status="SUCCESS",
                details={},
            )
        )
        return policy_source, trace, None

    if isinstance(policy_source, Path):
        return load_policy_file(policy_source, trace)

    if isinstance(policy_source, str):
        stripped = policy_source.lstrip()
        if stripped.startswith("{"):
            return load_policy_string(policy_source, trace)
        try:
            possible_path = Path(policy_source)
            if possible_path.exists() and possible_path.is_file():
                return load_policy_file(possible_path, trace)
        except OSError:
            pass
        return load_policy_string(policy_source, trace)

    trace.append(
        build_policy_loader_trace(
            event="unsupported_policy_source_type",
            status="FAIL",
            details={"input_type": type(policy_source).__name__},
        )
    )

    return None, trace, build_policy_loader_error(
        error_code="POLICY_LOADER_UNSUPPORTED_INPUT_TYPE",
        error_message="Unsupported policy source type.",
        trace=trace,
    )


def load_policy_file(
    file_path: Path,
    trace: list[dict[str, Any]],
) -> tuple[dict[str, Any] | None, list[dict[str, Any]], dict[str, Any] | None]:
    """
    Load a JSON policy file.

    Args:
        file_path: Path to the JSON policy file.
        trace: Existing policy loader trace.

    Returns:
        A tuple containing:
        - loaded policy object or None;
        - policy loader trace;
        - policy loader error object or None.
    """
    trace.append(
        build_policy_loader_trace(
            event="policy_file_detected",
            status="SUCCESS",
            details={"file_path": str(file_path)},
        )
    )

    try:
        raw_content = file_path.read_text(encoding="utf-8")
    except OSError as exc:
        trace.append(
            build_policy_loader_trace(
                event="policy_file_read_failed",
                status="FAIL",
                details={"error": str(exc)},
            )
        )
        return None, trace, build_policy_loader_error(
            error_code="POLICY_LOADER_FILE_READ_ERROR",
            error_message="Policy file could not be read.",
            trace=trace,
        )

    return load_policy_string(raw_content, trace)


def load_policy_string(
    raw_content: str,
    trace: list[dict[str, Any]],
) -> tuple[dict[str, Any] | None, list[dict[str, Any]], dict[str, Any] | None]:
    """
    Load a serialized JSON policy source.

    Args:
        raw_content: Serialized JSON content.
        trace: Existing policy loader trace.

    Returns:
        A tuple containing:
        - loaded policy object or None;
        - policy loader trace;
        - policy loader error object or None.
    """
    if not raw_content.strip():
        trace.append(
            build_policy_loader_trace(
                event="empty_policy_source",
                status="FAIL",
                details={},
            )
        )
        return None, trace, build_policy_loader_error(
            error_code="POLICY_LOADER_EMPTY_INPUT",
            error_message="Policy source is empty.",
            trace=trace,
        )

    try:
        loaded = json.loads(raw_content)
    except json.JSONDecodeError as exc:
        trace.append(
            build_policy_loader_trace(
                event="policy_json_decode_failed",
                status="FAIL",
                details={
                    "message": exc.msg,
                    "line": exc.lineno,
                    "column": exc.colno,
                },
            )
        )
        return None, trace, build_policy_loader_error(
            error_code="POLICY_LOADER_INVALID_JSON",
            error_message="Policy source is not valid JSON.",
            trace=trace,
        )

    if not isinstance(loaded, dict):
        trace.append(
            build_policy_loader_trace(
                event="policy_root_type_invalid",
                status="FAIL",
                details={"root_type": type(loaded).__name__},
            )
        )
        return None, trace, build_policy_loader_error(
            error_code="POLICY_LOADER_INVALID_ROOT_TYPE",
            error_message="Policy source root must be an object.",
            trace=trace,
        )

    trace.append(
        build_policy_loader_trace(
            event="policy_json_loaded",
            status="SUCCESS",
            details={},
        )
    )

    return loaded, trace, None


def validate_policy_set_structure(
    policy_set: dict[str, Any],
    trace: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """
    Validate the minimal expected policy set structure.

    Required top-level fields:
    - policy_set_id;
    - runtime_version;
    - status;
    - policies.

    Args:
        policy_set: Loaded policy set.
        trace: Policy loader trace.

    Returns:
        A policy loader error object if validation fails, otherwise None.
    """
    required_fields = {
        "policy_set_id": str,
        "runtime_version": str,
        "status": str,
        "policies": list,
    }

    for field_name, expected_type in required_fields.items():
        if field_name not in policy_set:
            trace.append(
                build_policy_loader_trace(
                    event="policy_set_required_field_missing",
                    status="FAIL",
                    details={"field": field_name},
                )
            )
            return build_policy_loader_error(
                error_code="POLICY_SET_REQUIRED_FIELD_MISSING",
                error_message=f"Required policy set field is missing: {field_name}",
                trace=trace,
            )

        if not isinstance(policy_set[field_name], expected_type):
            trace.append(
                build_policy_loader_trace(
                    event="policy_set_required_field_type_invalid",
                    status="FAIL",
                    details={
                        "field": field_name,
                        "expected_type": expected_type.__name__,
                        "actual_type": type(policy_set[field_name]).__name__,
                    },
                )
            )
            return build_policy_loader_error(
                error_code="POLICY_SET_REQUIRED_FIELD_TYPE_INVALID",
                error_message=f"Required policy set field has invalid type: {field_name}",
                trace=trace,
            )

    if not policy_set["policies"]:
        trace.append(
            build_policy_loader_trace(
                event="policy_list_empty",
                status="FAIL",
                details={},
            )
        )
        return build_policy_loader_error(
            error_code="POLICY_LIST_EMPTY",
            error_message="Policy set must contain at least one policy.",
            trace=trace,
        )

    trace.append(
        build_policy_loader_trace(
            event="policy_set_structure_validated",
            status="SUCCESS",
            details={"policy_count": len(policy_set["policies"])},
        )
    )

    return None


def validate_single_policy(
    policy: dict[str, Any],
    trace: list[dict[str, Any]],
    index: int,
) -> dict[str, Any] | None:
    """
    Validate one policy structure.

    Required policy fields:
    - policy_id;
    - category;
    - definition;
    - priority;
    - metadata.

    Args:
        policy: Policy object.
        trace: Policy loader trace.
        index: Policy index in the policy list.

    Returns:
        A policy loader error object if validation fails, otherwise None.
    """
    required_fields = {
        "policy_id": str,
        "category": str,
        "definition": dict,
        "priority": str,
        "metadata": dict,
    }

    if not isinstance(policy, dict):
        trace.append(
            build_policy_loader_trace(
                event="policy_type_invalid",
                status="FAIL",
                details={
                    "index": index,
                    "actual_type": type(policy).__name__,
                },
            )
        )
        return build_policy_loader_error(
            error_code="POLICY_TYPE_INVALID",
            error_message=f"Policy at index {index} must be an object.",
            trace=trace,
        )

    for field_name, expected_type in required_fields.items():
        if field_name not in policy:
            trace.append(
                build_policy_loader_trace(
                    event="policy_required_field_missing",
                    status="FAIL",
                    details={
                        "index": index,
                        "field": field_name,
                    },
                )
            )
            return build_policy_loader_error(
                error_code="POLICY_REQUIRED_FIELD_MISSING",
                error_message=f"Required policy field is missing: {field_name}",
                trace=trace,
            )

        if not isinstance(policy[field_name], expected_type):
            trace.append(
                build_policy_loader_trace(
                    event="policy_required_field_type_invalid",
                    status="FAIL",
                    details={
                        "index": index,
                        "field": field_name,
                        "expected_type": expected_type.__name__,
                        "actual_type": type(policy[field_name]).__name__,
                    },
                )
            )
            return build_policy_loader_error(
                error_code="POLICY_REQUIRED_FIELD_TYPE_INVALID",
                error_message=f"Required policy field has invalid type: {field_name}",
                trace=trace,
            )

    return validate_policy_definition(policy, trace, index)


def validate_policy_definition(
    policy: dict[str, Any],
    trace: list[dict[str, Any]],
    index: int,
) -> dict[str, Any] | None:
    """
    Validate the minimal expected policy definition.

    Required definition fields:
    - decision;
    - risk_level;
    - human_review;
    - description.

    Args:
        policy: Policy object.
        trace: Policy loader trace.
        index: Policy index in the policy list.

    Returns:
        A policy loader error object if validation fails, otherwise None.
    """
    definition = policy["definition"]
    required_definition_fields = {
        "decision": str,
        "risk_level": str,
        "human_review": bool,
        "description": str,
    }
    for field_name, expected_type in required_definition_fields.items():
        if field_name not in definition:
            return build_policy_loader_error(
                error_code="POLICY_DEFINITION_REQUIRED_FIELD_MISSING",
                error_message=f"Required policy definition field is missing: {field_name}",
                trace=trace,
            )
        if not isinstance(definition[field_name], expected_type):
            return build_policy_loader_error(
                error_code="POLICY_DEFINITION_REQUIRED_FIELD_TYPE_INVALID",
                error_message=f"Required policy definition field has invalid type: {field_name}",
                trace=trace,
            )

    if definition["decision"] not in {"ALLOW", "REVIEW", "BLOCK"}:
        return build_policy_loader_error(
            error_code="POLICY_DECISION_INVALID",
            error_message=f"Policy decision is invalid: {policy['policy_id']}",
            trace=trace,
        )
    if definition["risk_level"] not in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}:
        return build_policy_loader_error(
            error_code="POLICY_RISK_LEVEL_INVALID",
            error_message=f"Policy risk level is invalid: {policy['policy_id']}",
            trace=trace,
        )

    return None


def validate_policy_uniqueness(
    policies: list[dict[str, Any]],
    trace: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """
    Validate that policy identifiers are unique.

    Args:
        policies: List of policy objects.
        trace: Policy loader trace.

    Returns:
        A policy loader error object if validation fails, otherwise None.
    """
    seen_policy_ids: set[str] = set()
    seen_categories: set[str] = set()

    for policy in policies:
        policy_id = policy["policy_id"]

        if policy_id in seen_policy_ids:
            trace.append(
                build_policy_loader_trace(
                    event="duplicate_policy_id_detected",
                    status="FAIL",
                    details={"policy_id": policy_id},
                )
            )
            return build_policy_loader_error(
                error_code="POLICY_DUPLICATE_ID",
                error_message=f"Duplicate policy identifier detected: {policy_id}",
                trace=trace,
            )

        seen_policy_ids.add(policy_id)

        category = policy["category"]
        if category in seen_categories:
            trace.append(
                build_policy_loader_trace(
                    event="duplicate_policy_category_detected",
                    status="FAIL",
                    details={"category": category},
                )
            )
            return build_policy_loader_error(
                error_code="POLICY_DUPLICATE_CATEGORY",
                error_message=f"Duplicate policy category detected: {category}",
                trace=trace,
            )
        seen_categories.add(category)

    trace.append(
        build_policy_loader_trace(
            event="policy_uniqueness_validated",
            status="SUCCESS",
            details={"policy_count": len(policies)},
        )
    )

    return None


def normalize_policy_set(
    policy_set: dict[str, Any],
    trace: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Apply explicitly authorized normalizations.

    Authorized normalizations:
    - strip leading and trailing spaces in string fields;
    - sort policies deterministically by policy_id.

    Args:
        policy_set: Loaded policy set.
        trace: Policy loader trace.

    Returns:
        Normalized policy set.
    """
    normalized = dict(policy_set)

    normalized["policy_set_id"] = normalized["policy_set_id"].strip()
    normalized["runtime_version"] = normalized["runtime_version"].strip()
    normalized["status"] = normalized["status"].strip()

    normalized_policies: list[dict[str, Any]] = []

    for policy in normalized["policies"]:
        normalized_policy = dict(policy)
        normalized_definition = dict(policy["definition"])
        normalized_metadata = dict(policy["metadata"])

        normalized_policy["policy_id"] = normalized_policy["policy_id"].strip()
        normalized_policy["category"] = normalized_policy["category"].strip()
        normalized_policy["priority"] = normalized_policy["priority"].strip()

        normalized_definition["decision"] = normalized_definition["decision"].strip()
        normalized_definition["risk_level"] = normalized_definition["risk_level"].strip()
        normalized_definition["description"] = normalized_definition["description"].strip()

        normalized_policy["definition"] = normalized_definition
        normalized_policy["metadata"] = normalized_metadata

        normalized_policies.append(normalized_policy)

    normalized["policies"] = sorted(
        normalized_policies,
        key=lambda item: item["policy_id"],
    )

    trace.append(
        build_policy_loader_trace(
            event="policy_normalization_applied",
            status="SUCCESS",
            details={
                "normalizations": [
                    "strip_string_fields",
                    "sort_policies_by_policy_id",
                ]
            },
        )
    )

    return normalized


def load_policies(policy_source: str | Path | dict[str, Any]) -> dict[str, Any]:
    """
    Load and validate AXIOM governance policies.

    Args:
        policy_source: JSON file path, serialized JSON string or loaded JSON object.

    Returns:
        A policy loader success object or a policy loader fail object.
    """
    loaded, trace, error = load_json_policy_source(policy_source)

    if error is not None:
        return error

    if loaded is None:
        return build_policy_loader_error(
            error_code="POLICY_LOADER_UNKNOWN_LOAD_ERROR",
            error_message="Policy Loader failed to load policy source.",
            trace=trace,
        )

    structure_error = validate_policy_set_structure(loaded, trace)

    if structure_error is not None:
        return structure_error

    for index, policy in enumerate(loaded["policies"]):
        policy_error = validate_single_policy(policy, trace, index)

        if policy_error is not None:
            return policy_error

    uniqueness_error = validate_policy_uniqueness(loaded["policies"], trace)

    if uniqueness_error is not None:
        return uniqueness_error

    normalized = normalize_policy_set(loaded, trace)

    loaded_policy_ids = [policy["policy_id"] for policy in normalized["policies"]]
    covered_categories = sorted(
        {policy["category"] for policy in normalized["policies"]}
    )

    policy_loader_output = {
        "policy_loader_status": POLICY_LOADER_SUCCESS,
        "policies": normalized["policies"],
        "loaded_policy_ids": loaded_policy_ids,
        "covered_categories": covered_categories,
        "metadata": {
            "policy_set_id": normalized["policy_set_id"],
            "runtime_version": normalized["runtime_version"],
            "status": normalized["status"],
        },
        "policy_loader_trace": trace,
    }

    trace.append(
        build_policy_loader_trace(
            event="policy_loader_output_ready",
            status="SUCCESS",
            details={
                "policy_set_id": normalized["policy_set_id"],
                "loaded_policy_count": len(loaded_policy_ids),
                "covered_categories": covered_categories,
            },
        )
    )

    return policy_loader_output
