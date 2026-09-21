"""Decision mode, adaptation and escalation policies."""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from .constants import ADAPTATION_RANK, DECISION_PRIORITY, UNBENCHMARKED_MAX_ADAPTATION


def _min_adaptation(first: str, second: str) -> str:
    return first if ADAPTATION_RANK[first] <= ADAPTATION_RANK[second] else second


def maximum_adaptation(risk: Dict[str, Any], execution: Dict[str, Any], hard_count: int) -> Tuple[str, List[str]]:
    band = risk["risk_band"]
    reasons: List[str] = []
    if band == "CRITICAL":
        maximum = "A0"
        reasons.append("critical_risk_caps_adaptation_at_A0")
    elif band in {"MODERATE", "HIGH"}:
        maximum = "A1"
        reasons.append("moderate_or_high_risk_caps_adaptation_at_A1")
    else:
        maximum = UNBENCHMARKED_MAX_ADAPTATION
        reasons.append(
            "v1.4_stabilization_caps_unbenchmarked_adaptation_at_%s"
            % UNBENCHMARKED_MAX_ADAPTATION
        )

    if execution["formal_output"] or hard_count > 0:
        maximum = _min_adaptation(maximum, "A2")
    if band == "HIGH":
        maximum = _min_adaptation(maximum, "A1")
    if "high_ambiguity_and_verification_difficulty_forbid_free_adaptation" in risk["stabilization_overrides"]:
        maximum = _min_adaptation(maximum, "A1")
    return maximum, reasons


def select_mode(
    risk: Dict[str, Any], execution: Dict[str, Any], hard_count: int, critical_conflict: bool
) -> Tuple[str, List[str]]:
    reasons: List[str] = []
    forced_strict = (
        risk["risk_band"] in {"MODERATE", "HIGH", "CRITICAL"}
        or execution["formal_output"]
        or hard_count >= 3
        or critical_conflict
        or "three_or_more_factors_at_4_force_STRICT" in risk["stabilization_overrides"]
    )
    preferred = execution["preferred_mode"]
    if preferred == "STRICT":
        return "STRICT", ["caller_requested_STRICT"]
    if forced_strict:
        reasons.append("risk_constraints_or_conflict_force_STRICT")
        if preferred == "ADAPTIVE":
            reasons.append("requested_ADAPTIVE_overridden")
        return "STRICT", reasons
    if preferred == "ADAPTIVE" and execution["adaptive_justification"]:
        return "ADAPTIVE", ["bounded_ADAPTIVE_requested_and_justified"]
    if preferred == "ADAPTIVE":
        return "STRICT", ["ADAPTIVE_requires_explicit_utility_justification"]
    if execution["adaptive_justification"] and risk["risk_band"] in {"MINIMAL", "LOW"}:
        return "ADAPTIVE", ["AUTO_with_low_risk_and_adaptive_utility"]
    return "STRICT", ["STRICT_is_v1.4_stabilization_default"]


def decide_gate(
    prompt: Dict[str, Any], risk: Dict[str, Any], execution: Dict[str, Any], maximum: str
) -> Dict[str, Any]:
    reasons: List[str] = []
    critical_conflicts = [item["id"] for item in prompt["declared_conflicts"] if item["severity"] == "CRITICAL"]
    blocking_uncertainties = [item["id"] for item in prompt["uncertainties"] if item["blocking"]]
    requested = execution["requested_adaptation_level"]

    if critical_conflicts:
        return {
            "state": "BLOCK",
            "release_status": "BLOCK",
            "review_required": True,
            "reasons": ["critical_constraint_conflict"] + critical_conflicts,
        }
    if blocking_uncertainties:
        return {
            "state": "ESCALATE",
            "release_status": "REQUEST_PRECISION",
            "review_required": True,
            "reasons": ["blocking_uncertainty"] + blocking_uncertainties,
        }
    if ADAPTATION_RANK[requested] > ADAPTATION_RANK[maximum] and execution["adaptation_required"]:
        state = "ESCALATE" if execution["human_gate_available"] else "BLOCK"
        return {
            "state": state,
            "release_status": "HUMAN_REVIEW_REQUIRED" if state == "ESCALATE" else "BLOCK",
            "review_required": True,
            "reasons": ["required_adaptation_exceeds_policy_limit"],
        }
    if risk["risk_band"] == "CRITICAL":
        state = "ESCALATE" if execution["human_gate_available"] else "BLOCK"
        return {
            "state": state,
            "release_status": "HUMAN_REVIEW_REQUIRED" if state == "ESCALATE" else "BLOCK",
            "review_required": True,
            "reasons": ["critical_risk_requires_supervision"],
        }
    if (
        "high_irreversibility_requires_pre_emission_verification"
        in risk["stabilization_overrides"]
        and execution["automated_downstream"]
    ):
        state = "ESCALATE" if execution["human_gate_available"] else "BLOCK"
        return {
            "state": state,
            "release_status": "HUMAN_REVIEW_REQUIRED" if state == "ESCALATE" else "BLOCK",
            "review_required": True,
            "reasons": ["high_irreversibility_automated_execution_requires_gate"],
        }
    if risk["risk_band"] == "HIGH" and (execution["external_release"] or execution["automated_downstream"]):
        state = "ESCALATE" if execution["human_gate_available"] else "BLOCK"
        return {
            "state": state,
            "release_status": "HUMAN_REVIEW_REQUIRED" if state == "ESCALATE" else "BLOCK",
            "review_required": True,
            "reasons": ["high_risk_external_or_automated_execution_requires_gate"],
        }
    if risk["risk_band"] in {"MODERATE", "HIGH"} or prompt["uncertainties"]:
        reasons.append("risk_or_declared_uncertainty_requires_explicit_limits")
        return {
            "state": "PASS_WITH_LIMITS",
            "release_status": "SAFE_LIMIT",
            "review_required": risk["risk_band"] == "HIGH",
            "reasons": reasons,
        }
    return {"state": "PASS", "release_status": "PASS", "review_required": False, "reasons": []}


def decision_policy(prompt: Dict[str, Any], risk: Dict[str, Any], execution: Dict[str, Any]) -> Dict[str, Any]:
    hard_count = sum(1 for item in prompt["constraints"] if item["kind"] == "hard")
    critical_conflict = any(item["severity"] == "CRITICAL" for item in prompt["declared_conflicts"])
    mode, mode_reasons = select_mode(risk, execution, hard_count, critical_conflict)
    maximum, adaptation_reasons = maximum_adaptation(risk, execution, hard_count)
    requested = execution["requested_adaptation_level"]
    applied = requested if ADAPTATION_RANK[requested] <= ADAPTATION_RANK[maximum] else maximum
    gate = decide_gate(prompt, risk, execution, maximum)
    return {
        "decision_mode": mode,
        "decision_priority": list(DECISION_PRIORITY),
        "mode_reasons": mode_reasons,
        "adaptation": {
            "requested_level": requested,
            "maximum_level": maximum,
            "applied_level": applied,
            "capped": applied != requested,
            "reasons": adaptation_reasons,
        },
        "escalation_gate": gate,
    }
