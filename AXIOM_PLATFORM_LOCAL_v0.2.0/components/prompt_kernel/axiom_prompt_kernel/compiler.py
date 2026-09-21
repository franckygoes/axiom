"""Compile an AXIOM Prompt Contract into governed Agent Core packets."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

from .constants import (
    ABSOLUTE_FORBIDDEN_MOVES,
    ARCHITECTURE_VERSION,
    KERNEL_VERSION,
    OUTPUT_SCHEMA_VERSION,
)
from .contracts import normalize_input
from .policy import decision_policy
from .risk import calculate_risk


def _canonical_hash(value: Any) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def _constraint_matrix(prompt: Dict[str, Any]) -> Dict[str, List[Dict[str, str]]]:
    return {
        "hard_constraints": [item for item in prompt["constraints"] if item["kind"] == "hard"],
        "soft_constraints": [item for item in prompt["constraints"] if item["kind"] == "soft"],
        "stylistic_preferences": [item for item in prompt["constraints"] if item["kind"] == "style"],
    }


def _forbidden_moves(prompt: Dict[str, Any]) -> List[str]:
    values = list(ABSOLUTE_FORBIDDEN_MOVES) + list(prompt["forbidden_actions"])
    return list(dict.fromkeys(values))


def compile_prompt_contract(document: Any) -> Dict[str, Any]:
    """Return a deterministic, governed task packet or raise ContractError."""

    normalized = normalize_input(document)
    prompt = normalized["prompt_contract"]
    risk = calculate_risk(normalized["risk_inputs"])
    policy = decision_policy(prompt, risk, normalized["execution_context"])
    compilation_id = _canonical_hash(
        {
            "architecture_version": ARCHITECTURE_VERSION,
            "kernel_version": KERNEL_VERSION,
            "input": normalized,
        }
    )

    matrix = _constraint_matrix(prompt)
    forbidden = _forbidden_moves(prompt)
    gate = policy["escalation_gate"]
    automation_eligible = (
        gate["state"] in {"PASS", "PASS_WITH_LIMITS"}
        and risk["risk_band"] in {"MINIMAL", "LOW", "MODERATE"}
        and not gate["review_required"]
        and "high_irreversibility_requires_pre_emission_verification"
        not in risk["stabilization_overrides"]
    )

    return {
        "schema_version": OUTPUT_SCHEMA_VERSION,
        "status": gate["state"],
        "request_id": normalized["request_id"],
        "compilation_id": compilation_id,
        "architecture_version": ARCHITECTURE_VERSION,
        "kernel_version": KERNEL_VERSION,
        "internal_task_model": {
            "objective": prompt["task"],
            "context": prompt["context"],
            "assigned_role": prompt["role"],
            "task_type": prompt["task_type"],
            "subobjectives": prompt["subobjectives"],
            "input_quality_state": "BLOCKING_AMBIGUITY"
            if any(item["blocking"] for item in prompt["uncertainties"])
            else ("DECLARED_UNCERTAINTY" if prompt["uncertainties"] else "STABLE"),
        },
        "execution_spec": {
            "output_contract": prompt["output_contract"],
            "success_criteria": prompt["success_criteria"],
            "constraint_matrix": matrix,
            "forbidden_moves_register": forbidden,
            "declared_conflicts": prompt["declared_conflicts"],
            "uncertainties": prompt["uncertainties"],
        },
        "risk_assessment": risk,
        "decision_policy": policy,
        "agent_interface": {
            "agent_task_packet": {
                "objective": prompt["task"],
                "allowed_actions": prompt["allowed_actions"],
                "forbidden_actions": forbidden,
                "success_criteria": prompt["success_criteria"],
                "stop_conditions": prompt["stop_conditions"],
                "verification_requirements": prompt["verification_requirements"],
                "escalation_rules": prompt["escalation_rules"],
                "trace_level": prompt["trace_level"],
                "risk_band": risk["risk_band"],
            },
            "guardrails_packet": {
                "hard_constraints": matrix["hard_constraints"],
                "policy_mode": policy["decision_mode"],
                "adaptation_limits": policy["adaptation"],
                "review_required": gate["review_required"],
                "interrupt_conditions": prompt["stop_conditions"],
            },
            "verification_packet": {
                "expected_evidence": prompt["expected_evidence"],
                "validation_checkpoints": prompt["verification_requirements"],
                "confidence_threshold": None,
                "retry_conditions": ["retry_only_if_policy_allows", "maximum_cycles_defined_by_agent_blueprint"],
                "fail_safe_behavior": "ESCALATE_OR_BLOCK",
            },
        },
        "release": {
            "status": gate["release_status"],
            "automation_eligible": automation_eligible,
            "review_required": gate["review_required"],
            "reasons": gate["reasons"],
        },
        "audit_trace": {
            "architecture_version": ARCHITECTURE_VERSION,
            "kernel_version": KERNEL_VERSION,
            "compilation_id": compilation_id,
            "decision_mode": policy["decision_mode"],
            "risk_score": risk["score"],
            "risk_band": risk["risk_band"],
            "adaptation_level": policy["adaptation"]["applied_level"],
            "compliance_state": gate["state"],
            "escalation_state": gate["state"] if gate["state"] in {"ESCALATE", "BLOCK"} else "NONE",
            "primary_risk_drivers": [item["factor"] for item in risk["risk_drivers"][:3]],
            "policy_trace": policy["mode_reasons"] + policy["adaptation"]["reasons"] + gate["reasons"],
        },
    }
