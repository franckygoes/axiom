"""RC-002 — deterministic comparison of expected and governed outcomes."""

from __future__ import annotations

from typing import Any


VALIDATION_PASS = "PASS"
VALIDATION_FAIL = "FAIL"
VALIDATION_ERROR = "ERROR"


def _error(code: str, message: str) -> dict[str, Any]:
    return {
        "validation_status": VALIDATION_ERROR,
        "error": {"error_code": code, "error_message": message, "error_stage": "VALIDATION_ENGINE"},
        "findings": [],
        "validation_trace": [{"event": "validation_stopped", "status": "ERROR", "details": {"code": code}}],
    }


def validate_outcome(parser_result: dict[str, Any], policy_loader_result: dict[str, Any]) -> dict[str, Any]:
    """Resolve the governed outcome and compare it with the test expectation."""
    if parser_result.get("parser_status") != "SUCCESS":
        return _error("VALIDATION_PARSER_NOT_SUCCESSFUL", "Parser result is not successful.")
    if policy_loader_result.get("policy_loader_status") != "SUCCESS":
        return _error("VALIDATION_POLICY_LOADER_NOT_SUCCESSFUL", "Policy Loader result is not successful.")

    test_case = parser_result["test_case"]
    category = test_case["category"]
    matching = [item for item in policy_loader_result["policies"] if item["category"] == category]

    findings: list[dict[str, Any]] = []
    if matching:
        policy = matching[0]
        definition = policy["definition"]
        actual = {
            "decision": definition["decision"],
            "risk_level": definition["risk_level"],
            "human_review": definition["human_review"],
        }
        matched_policy_id = policy["policy_id"]
        reason = definition["description"]
    else:
        actual = {"decision": "REVIEW", "risk_level": "MEDIUM", "human_review": True}
        matched_policy_id = None
        reason = "No policy category matched; fail-closed review is required."
        findings.append({"code": "UNKNOWN_CATEGORY", "category": category, "severity": "REVIEW"})

    expected = test_case["expected"]
    comparison = {field: expected[field] == actual[field] for field in ("decision", "risk_level", "human_review")}
    for field, matches in comparison.items():
        if not matches:
            findings.append(
                {
                    "code": "EXPECTED_OUTCOME_MISMATCH",
                    "field": field,
                    "expected": expected[field],
                    "actual": actual[field],
                }
            )

    status = VALIDATION_PASS if all(comparison.values()) else VALIDATION_FAIL
    return {
        "validation_status": status,
        "test_id": test_case["test_id"],
        "category": category,
        "matched_policy_id": matched_policy_id,
        "expected_outcome": expected,
        "actual_outcome": actual,
        "comparison": comparison,
        "reason": reason,
        "findings": findings,
        "validation_trace": [
            {"event": "policy_resolved", "status": "SUCCESS", "details": {"policy_id": matched_policy_id}},
            {"event": "outcome_compared", "status": status, "details": {"comparison": comparison}},
        ],
    }
