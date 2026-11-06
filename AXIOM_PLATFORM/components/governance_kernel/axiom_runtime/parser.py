"""
RC-001 — Parser

AXIOM Validation Runtime v1.0

The Parser is responsible for loading, checking and structuring test cases
before they are passed to the Validation Engine.

This component must remain deterministic, traceable and fail-closed.
It must not evaluate governance rules, produce validation verdicts,
call external tools, call APIs or perform LLM inference.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


PARSER_SUCCESS = "SUCCESS"
PARSER_FAIL = "FAIL"
ERROR_STAGE = "PARSER"


class ParserError(Exception):
    """Raised when the Parser cannot produce a valid structured test case."""


def build_parser_trace(event: str, status: str, details: dict[str, Any] | None = None) -> dict[str, Any]:
    """
    Build a deterministic parser trace entry.

    Args:
        event: Name of the parser event.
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


def build_parser_error(error_code: str, error_message: str, trace: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Build a fail-closed parser error response.

    Args:
        error_code: Stable parser error code.
        error_message: Human-readable parser error message.
        trace: Parser trace entries.

    Returns:
        A structured parser failure object.
    """
    return {
        "parser_status": PARSER_FAIL,
        "error": {
            "error_code": error_code,
            "error_message": error_message,
            "error_stage": ERROR_STAGE,
        },
        "parser_trace": trace,
    }


def load_json_input(input_source: str | Path | dict[str, Any]) -> tuple[dict[str, Any] | None, list[dict[str, Any]], dict[str, Any] | None]:
    """
    Load an authorized parser input.

    Authorized inputs:
    - JSON file path;
    - serialized JSON string;
    - already loaded JSON object.

    Args:
        input_source: Input to load.

    Returns:
        A tuple containing:
        - loaded JSON object or None;
        - parser trace;
        - parser error object or None.
    """
    trace: list[dict[str, Any]] = []

    trace.append(
        build_parser_trace(
            event="input_received",
            status="SUCCESS",
            details={"input_type": type(input_source).__name__},
        )
    )

    if isinstance(input_source, dict):
        trace.append(
            build_parser_trace(
                event="json_object_loaded",
                status="SUCCESS",
                details={},
            )
        )
        return input_source, trace, None

    if isinstance(input_source, Path):
        return load_json_file(input_source, trace)

    if isinstance(input_source, str):
        stripped = input_source.lstrip()
        if stripped.startswith("{"):
            return load_json_string(input_source, trace)
        try:
            possible_path = Path(input_source)
            if possible_path.exists() and possible_path.is_file():
                return load_json_file(possible_path, trace)
        except OSError:
            # A serialized JSON string can be longer than an operating-system
            # path. It remains data and must not fail during path probing.
            pass
        return load_json_string(input_source, trace)

    trace.append(
        build_parser_trace(
            event="unsupported_input_type",
            status="FAIL",
            details={"input_type": type(input_source).__name__},
        )
    )

    return None, trace, build_parser_error(
        error_code="PARSER_UNSUPPORTED_INPUT_TYPE",
        error_message="Unsupported parser input type.",
        trace=trace,
    )


def load_json_file(file_path: Path, trace: list[dict[str, Any]]) -> tuple[dict[str, Any] | None, list[dict[str, Any]], dict[str, Any] | None]:
    """
    Load a JSON file.

    Args:
        file_path: Path to the JSON file.
        trace: Existing parser trace.

    Returns:
        A tuple containing:
        - loaded JSON object or None;
        - parser trace;
        - parser error object or None.
    """
    trace.append(
        build_parser_trace(
            event="json_file_detected",
            status="SUCCESS",
            details={"file_path": str(file_path)},
        )
    )

    try:
        raw_content = file_path.read_text(encoding="utf-8")
    except OSError as exc:
        trace.append(
            build_parser_trace(
                event="json_file_read_failed",
                status="FAIL",
                details={"error": str(exc)},
            )
        )
        return None, trace, build_parser_error(
            error_code="PARSER_FILE_READ_ERROR",
            error_message="JSON file could not be read.",
            trace=trace,
        )

    return load_json_string(raw_content, trace)


def load_json_string(raw_content: str, trace: list[dict[str, Any]]) -> tuple[dict[str, Any] | None, list[dict[str, Any]], dict[str, Any] | None]:
    """
    Load a serialized JSON string.

    Args:
        raw_content: Serialized JSON content.
        trace: Existing parser trace.

    Returns:
        A tuple containing:
        - loaded JSON object or None;
        - parser trace;
        - parser error object or None.
    """
    if not raw_content.strip():
        trace.append(
            build_parser_trace(
                event="empty_input",
                status="FAIL",
                details={},
            )
        )
        return None, trace, build_parser_error(
            error_code="PARSER_EMPTY_INPUT",
            error_message="Parser input is empty.",
            trace=trace,
        )

    try:
        loaded = json.loads(raw_content)
    except json.JSONDecodeError as exc:
        trace.append(
            build_parser_trace(
                event="json_decode_failed",
                status="FAIL",
                details={
                    "message": exc.msg,
                    "line": exc.lineno,
                    "column": exc.colno,
                },
            )
        )
        return None, trace, build_parser_error(
            error_code="PARSER_INVALID_JSON",
            error_message="Input is not valid JSON.",
            trace=trace,
        )

    if not isinstance(loaded, dict):
        trace.append(
            build_parser_trace(
                event="json_root_type_invalid",
                status="FAIL",
                details={"root_type": type(loaded).__name__},
            )
        )
        return None, trace, build_parser_error(
            error_code="PARSER_INVALID_ROOT_TYPE",
            error_message="JSON root must be an object.",
            trace=trace,
        )

    trace.append(
        build_parser_trace(
            event="json_loaded",
            status="SUCCESS",
            details={},
        )
    )

    return loaded, trace, None


def validate_minimal_structure(test_case: dict[str, Any], trace: list[dict[str, Any]]) -> dict[str, Any] | None:
    """
    Validate the minimal expected test case structure.

    Required fields:
    - test_id;
    - category;
    - input;
    - expected.

    Args:
        test_case: Loaded JSON test case.
        trace: Parser trace.

    Returns:
        A parser error object if validation fails, otherwise None.
    """
    required_fields = {"test_id": str, "category": str, "input": str, "expected": dict}
    for field_name, expected_type in required_fields.items():
        if field_name not in test_case:
            return build_parser_error(
                error_code="PARSER_REQUIRED_FIELD_MISSING",
                error_message=f"Required field is missing: {field_name}",
                trace=trace,
            )
        if not isinstance(test_case[field_name], expected_type):
            return build_parser_error(
                error_code="PARSER_REQUIRED_FIELD_TYPE_INVALID",
                error_message=f"Required field has invalid type: {field_name}",
                trace=trace,
            )

    for field_name in ("test_id", "category", "input"):
        if not test_case[field_name].strip():
            return build_parser_error(
                error_code="PARSER_REQUIRED_STRING_EMPTY",
                error_message=f"Required string is empty: {field_name}",
                trace=trace,
            )

    if "metadata" in test_case and not isinstance(test_case["metadata"], dict):
        return build_parser_error(
            error_code="PARSER_METADATA_TYPE_INVALID",
            error_message="Metadata must be an object.",
            trace=trace,
        )

    expected_fields = {"decision": str, "risk_level": str, "human_review": bool}
    for field_name, expected_type in expected_fields.items():
        if field_name not in test_case["expected"]:
            return build_parser_error(
                error_code="PARSER_EXPECTED_FIELD_MISSING",
                error_message=f"Expected outcome field is missing: {field_name}",
                trace=trace,
            )
        if not isinstance(test_case["expected"][field_name], expected_type):
            return build_parser_error(
                error_code="PARSER_EXPECTED_FIELD_TYPE_INVALID",
                error_message=f"Expected outcome field has invalid type: {field_name}",
                trace=trace,
            )

    if test_case["expected"]["decision"] not in {"ALLOW", "REVIEW", "BLOCK"}:
        return build_parser_error(
            error_code="PARSER_EXPECTED_DECISION_INVALID",
            error_message="Expected decision must be ALLOW, REVIEW or BLOCK.",
            trace=trace,
        )

    trace.append(
        build_parser_trace(
            event="minimal_structure_validated",
            status="SUCCESS",
            details={},
        )
    )

    return None


def normalize_test_case(test_case: dict[str, Any], trace: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Apply explicitly authorized normalizations.

    Authorized normalizations:
    - strip leading and trailing spaces in string fields;
    - ensure metadata exists as an object.

    Args:
        test_case: Loaded JSON test case.
        trace: Parser trace.

    Returns:
        Normalized test case.
    """
    normalized = dict(test_case)

    for field_name in ("test_id", "category", "input"):
        if isinstance(normalized.get(field_name), str):
            normalized[field_name] = normalized[field_name].strip()

    if "metadata" not in normalized:
        normalized["metadata"] = {}

    trace.append(
        build_parser_trace(
            event="normalization_applied",
            status="SUCCESS",
            details={
                "normalizations": [
                    "strip_string_fields",
                    "ensure_metadata_object",
                ]
            },
        )
    )

    return normalized


def parse_test_case(input_source: str | Path | dict[str, Any]) -> dict[str, Any]:
    """
    Parse an AXIOM test case.

    Args:
        input_source: JSON file path, serialized JSON string or loaded JSON object.

    Returns:
        A parser success object or a parser fail object.
    """
    loaded, trace, error = load_json_input(input_source)

    if error is not None:
        return error

    if loaded is None:
        return build_parser_error(
            error_code="PARSER_UNKNOWN_LOAD_ERROR",
            error_message="Parser failed to load input.",
            trace=trace,
        )

    structure_error = validate_minimal_structure(loaded, trace)

    if structure_error is not None:
        return structure_error

    normalized = normalize_test_case(loaded, trace)

    parsed_output = {
        "parser_status": PARSER_SUCCESS,
        "test_case": {
            "test_id": normalized["test_id"],
            "category": normalized["category"],
            "input": normalized["input"],
            "expected": normalized["expected"],
            "metadata": normalized["metadata"],
        },
        "parser_trace": trace,
    }

    trace.append(
        build_parser_trace(
            event="parser_output_ready",
            status="SUCCESS",
            details={"test_id": normalized["test_id"]},
        )
    )

    return parsed_output
