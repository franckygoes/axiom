"""RC-003 — sole authority for the validation-runtime decision."""

from __future__ import annotations

from typing import Any


def apply_decision_rules(validation_result: dict[str, Any]) -> dict[str, Any]:
    """Publish the governed actual outcome without inventing a missing result."""
    if validation_result.get("validation_status") not in {"PASS", "FAIL"}:
        return {
            "decision_status": "FAIL",
            "error": {
                "error_code": "DECISION_VALIDATION_NOT_DECIDABLE",
                "error_message": "Validation result cannot produce a decision.",
                "error_stage": "DECISION_RULES",
            },
        }

    actual = validation_result["actual_outcome"]
    return {
        "decision_status": "SUCCESS",
        "decision": actual["decision"],
        "risk_level": actual["risk_level"],
        "human_review": actual["human_review"],
        "reason": validation_result["reason"],
        "matched_policy_id": validation_result["matched_policy_id"],
    }
