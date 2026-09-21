"""Strict contracts for Prompt Kernel packets, blueprints and execution plans."""

from __future__ import annotations

import math
import re
from typing import Any, Dict, Iterable, List, Mapping

from .constants import (
    ACCEPTED_KERNEL,
    BLUEPRINT_SCHEMA_VERSION,
    MAXIMUM_CYCLES_LIMIT,
    MAXIMUM_RETRIES_LIMIT,
    PLAN_SCHEMA_VERSION,
)
from .errors import CoreError


def _mapping(value: Any, path: str) -> Dict[str, Any]:
    if not isinstance(value, Mapping):
        raise CoreError("TYPE_ERROR", "Expected an object", path)
    return dict(value)


def _fields(value: Mapping[str, Any], required: Iterable[str], allowed: Iterable[str], path: str) -> None:
    required_set = set(required)
    missing = sorted(required_set - set(value))
    extra = sorted(set(value) - set(allowed))
    if missing:
        raise CoreError("MISSING_FIELD", "Required fields are missing", path, missing)
    if extra:
        raise CoreError("UNKNOWN_FIELD", "Unknown fields are not allowed", path, extra)


def _string(value: Any, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CoreError("VALUE_ERROR", "Expected a non-empty string", path)
    return value.strip()


def _bool(value: Any, path: str) -> bool:
    if not isinstance(value, bool):
        raise CoreError("TYPE_ERROR", "Expected a boolean", path)
    return value


def _integer(value: Any, path: str, minimum: int, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise CoreError("RANGE_ERROR", "Integer is outside the accepted range", path)
    return value


def _list(value: Any, path: str) -> List[Any]:
    if not isinstance(value, list):
        raise CoreError("TYPE_ERROR", "Expected an array", path)
    return list(value)


def _strings(value: Any, path: str, allow_empty: bool = True) -> List[str]:
    normalized = [_string(item, "%s[%d]" % (path, index)) for index, item in enumerate(_list(value, path))]
    if not allow_empty and not normalized:
        raise CoreError("VALUE_ERROR", "Expected at least one item", path)
    if len(normalized) != len(set(normalized)):
        raise CoreError("DUPLICATE_VALUE", "Duplicate values are not allowed", path)
    return normalized


def _json(value: Any, path: str, active: Any = None) -> Any:
    active_ids = set() if active is None else active
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise CoreError("JSON_VALUE_ERROR", "Non-finite numbers are not valid JSON", path)
        return value
    if isinstance(value, Mapping):
        marker = id(value)
        if marker in active_ids:
            raise CoreError("JSON_VALUE_ERROR", "Cyclic objects are not valid JSON", path)
        active_ids.add(marker)
        normalized: Dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise CoreError("JSON_VALUE_ERROR", "JSON object keys must be strings", path)
            normalized[key] = _json(item, "%s.%s" % (path, key), active_ids)
        active_ids.remove(marker)
        return normalized
    if isinstance(value, list):
        marker = id(value)
        if marker in active_ids:
            raise CoreError("JSON_VALUE_ERROR", "Cyclic arrays are not valid JSON", path)
        active_ids.add(marker)
        normalized_list = [_json(item, "%s[%d]" % (path, index), active_ids) for index, item in enumerate(value)]
        active_ids.remove(marker)
        return normalized_list
    raise CoreError("JSON_VALUE_ERROR", "Value is not compatible with JSON", path)


def normalize_json_value(value: Any, path: str = "value") -> Any:
    return _json(value, path)


def normalize_prompt_packet(document: Any) -> Dict[str, Any]:
    root = _mapping(document, "prompt_packet")
    required = {
        "schema_version",
        "status",
        "request_id",
        "compilation_id",
        "architecture_version",
        "kernel_version",
        "agent_interface",
        "release",
    }
    missing = sorted(required - set(root))
    if missing:
        raise CoreError("MISSING_FIELD", "Prompt Kernel packet is incomplete", "prompt_packet", missing)
    if root["schema_version"] != ACCEPTED_KERNEL["output_schema_version"]:
        raise CoreError("KERNEL_COMPATIBILITY_ERROR", "Unsupported Prompt Kernel output schema", "schema_version")
    if root["architecture_version"] != ACCEPTED_KERNEL["architecture_version"]:
        raise CoreError("KERNEL_COMPATIBILITY_ERROR", "Unsupported AXIOM architecture", "architecture_version")
    if root["kernel_version"] != ACCEPTED_KERNEL["kernel_version"]:
        raise CoreError("KERNEL_COMPATIBILITY_ERROR", "Unsupported Prompt Kernel version", "kernel_version")
    status = _string(root["status"], "status")
    request_id = _string(root["request_id"], "request_id")
    compilation_id = _string(root["compilation_id"], "compilation_id")
    if re.fullmatch(r"sha256:[0-9a-f]{64}", compilation_id) is None:
        raise CoreError("VALUE_ERROR", "Invalid compilation identifier", "compilation_id")

    interface = _mapping(root["agent_interface"], "agent_interface")
    for field in ("agent_task_packet", "guardrails_packet", "verification_packet"):
        if field not in interface:
            raise CoreError("MISSING_FIELD", "Agent interface is incomplete", "agent_interface", [field])
    task = _mapping(interface["agent_task_packet"], "agent_interface.agent_task_packet")
    task_required = {
        "objective",
        "allowed_actions",
        "forbidden_actions",
        "success_criteria",
        "stop_conditions",
        "verification_requirements",
        "escalation_rules",
        "trace_level",
        "risk_band",
    }
    missing_task = sorted(task_required - set(task))
    if missing_task:
        raise CoreError("MISSING_FIELD", "Agent Task Packet is incomplete", "agent_task_packet", missing_task)
    allowed = _strings(task["allowed_actions"], "agent_task_packet.allowed_actions", allow_empty=False)
    forbidden = _strings(task["forbidden_actions"], "agent_task_packet.forbidden_actions")
    overlap = sorted(set(allowed) & set(forbidden))
    if overlap:
        raise CoreError("ACTION_POLICY_CONFLICT", "Actions are both allowed and forbidden", "agent_task_packet", overlap)

    guardrails = _mapping(interface["guardrails_packet"], "agent_interface.guardrails_packet")
    verification = _mapping(interface["verification_packet"], "agent_interface.verification_packet")
    guardrail_required = {
        "hard_constraints",
        "policy_mode",
        "adaptation_limits",
        "review_required",
        "interrupt_conditions",
    }
    missing_guardrails = sorted(guardrail_required - set(guardrails))
    if missing_guardrails:
        raise CoreError("MISSING_FIELD", "Guardrails Packet is incomplete", "guardrails_packet", missing_guardrails)
    verification_required = {
        "expected_evidence",
        "validation_checkpoints",
        "confidence_threshold",
        "retry_conditions",
        "fail_safe_behavior",
    }
    missing_verification = sorted(verification_required - set(verification))
    if missing_verification:
        raise CoreError(
            "MISSING_FIELD", "Verification Packet is incomplete", "verification_packet", missing_verification
        )
    release = _mapping(root["release"], "release")
    release_required = {"status", "automation_eligible", "review_required", "reasons"}
    missing_release = sorted(release_required - set(release))
    if missing_release:
        raise CoreError("MISSING_FIELD", "Release decision is incomplete", "release", missing_release)

    release_status = _string(release["status"], "release.status")
    release_review = _bool(release["review_required"], "release.review_required")
    guardrail_review = _bool(guardrails["review_required"], "guardrails_packet.review_required")
    if release_review != guardrail_review:
        raise CoreError("PACKET_CONSISTENCY_ERROR", "Review requirements conflict inside the packet")
    expected_release = {
        "PASS": "PASS",
        "PASS_WITH_LIMITS": "SAFE_LIMIT",
        "ESCALATE": "HUMAN_REVIEW_REQUIRED",
        "BLOCK": "BLOCK",
    }
    if status not in expected_release or release_status != expected_release[status]:
        raise CoreError("PACKET_CONSISTENCY_ERROR", "Prompt and release statuses conflict")
    trace_level = _string(task["trace_level"], "agent_task_packet.trace_level").upper()
    if trace_level not in {"MINIMAL", "STANDARD", "DETAILED"}:
        raise CoreError("ENUM_ERROR", "Unknown trace level", "agent_task_packet.trace_level")
    risk_band = _string(task["risk_band"], "agent_task_packet.risk_band").upper()
    if risk_band not in {"MINIMAL", "LOW", "MODERATE", "HIGH", "CRITICAL"}:
        raise CoreError("ENUM_ERROR", "Unknown risk band", "agent_task_packet.risk_band")
    policy_mode = _string(guardrails["policy_mode"], "guardrails_packet.policy_mode").upper()
    if policy_mode not in {"STRICT", "ADAPTIVE"}:
        raise CoreError("ENUM_ERROR", "Unknown policy mode", "guardrails_packet.policy_mode")
    interrupt_conditions = _strings(
        guardrails["interrupt_conditions"], "guardrails_packet.interrupt_conditions", False
    )
    stop_conditions = _strings(task["stop_conditions"], "agent_task_packet.stop_conditions", False)
    if interrupt_conditions != stop_conditions:
        raise CoreError("PACKET_CONSISTENCY_ERROR", "Stop and interrupt conditions differ")
    validation_checkpoints = _strings(
        verification["validation_checkpoints"], "verification_packet.validation_checkpoints", False
    )
    verification_requirements = _strings(
        task["verification_requirements"], "agent_task_packet.verification_requirements", False
    )
    if validation_checkpoints != verification_requirements:
        raise CoreError("PACKET_CONSISTENCY_ERROR", "Verification checkpoints differ")
    if verification["fail_safe_behavior"] != "ESCALATE_OR_BLOCK":
        raise CoreError("PACKET_CONSISTENCY_ERROR", "Fail-safe behavior is incompatible")
    if verification["confidence_threshold"] is not None:
        raise CoreError("PACKET_CONSISTENCY_ERROR", "Prompt Kernel 0.1 confidence threshold must be null")
    _strings(verification["expected_evidence"], "verification_packet.expected_evidence")
    _strings(verification["retry_conditions"], "verification_packet.retry_conditions", False)

    return {
        "schema_version": root["schema_version"],
        "status": status,
        "request_id": request_id,
        "compilation_id": compilation_id,
        "architecture_version": root["architecture_version"],
        "kernel_version": root["kernel_version"],
        "agent_task_packet": {
            "objective": _string(task["objective"], "agent_task_packet.objective"),
            "allowed_actions": allowed,
            "forbidden_actions": forbidden,
            "success_criteria": _strings(task["success_criteria"], "agent_task_packet.success_criteria", False),
            "stop_conditions": stop_conditions,
            "verification_requirements": verification_requirements,
            "escalation_rules": _strings(task["escalation_rules"], "agent_task_packet.escalation_rules", False),
            "trace_level": trace_level,
            "risk_band": risk_band,
        },
        "guardrails_packet": _json(guardrails, "agent_interface.guardrails_packet"),
        "verification_packet": _json(verification, "agent_interface.verification_packet"),
        "release": {
            "status": release_status,
            "automation_eligible": _bool(release["automation_eligible"], "release.automation_eligible"),
            "review_required": release_review,
            "reasons": _strings(release["reasons"], "release.reasons"),
        },
    }


def normalize_blueprint(document: Any) -> Dict[str, Any]:
    root = _mapping(document, "blueprint")
    fields = {
        "schema_version",
        "blueprint_id",
        "agent_id",
        "agent_name",
        "agent_version",
        "mission_statement",
        "operational_scope",
        "actions_whitelist",
        "actions_blacklist",
        "execution_policy",
        "audit_policy",
    }
    _fields(root, fields, fields, "blueprint")
    if root["schema_version"] != BLUEPRINT_SCHEMA_VERSION:
        raise CoreError("SCHEMA_VERSION_ERROR", "Unsupported blueprint schema", "blueprint.schema_version")
    whitelist = _strings(root["actions_whitelist"], "blueprint.actions_whitelist", False)
    blacklist = _strings(root["actions_blacklist"], "blueprint.actions_blacklist")
    overlap = sorted(set(whitelist) & set(blacklist))
    if overlap:
        raise CoreError("ACTION_POLICY_CONFLICT", "Blueprint actions conflict", "blueprint", overlap)
    execution = _mapping(root["execution_policy"], "blueprint.execution_policy")
    execution_fields = {"max_cycles", "max_retries_per_step", "verification_confidence_minimum"}
    _fields(execution, execution_fields, execution_fields, "blueprint.execution_policy")
    audit = _mapping(root["audit_policy"], "blueprint.audit_policy")
    audit_fields = {"trace_level", "hash_chain_required"}
    _fields(audit, audit_fields, audit_fields, "blueprint.audit_policy")
    audit_trace_level = _string(audit["trace_level"], "blueprint.audit_policy.trace_level").upper()
    if audit_trace_level not in {"MINIMAL", "STANDARD", "DETAILED"}:
        raise CoreError("ENUM_ERROR", "Unknown audit trace level", "blueprint.audit_policy.trace_level")
    return {
        "schema_version": root["schema_version"],
        "blueprint_id": _string(root["blueprint_id"], "blueprint.blueprint_id"),
        "agent_id": _string(root["agent_id"], "blueprint.agent_id"),
        "agent_name": _string(root["agent_name"], "blueprint.agent_name"),
        "agent_version": _string(root["agent_version"], "blueprint.agent_version"),
        "mission_statement": _string(root["mission_statement"], "blueprint.mission_statement"),
        "operational_scope": _strings(root["operational_scope"], "blueprint.operational_scope", False),
        "actions_whitelist": whitelist,
        "actions_blacklist": blacklist,
        "execution_policy": {
            "max_cycles": _integer(execution["max_cycles"], "blueprint.execution_policy.max_cycles", 1, MAXIMUM_CYCLES_LIMIT),
            "max_retries_per_step": _integer(
                execution["max_retries_per_step"],
                "blueprint.execution_policy.max_retries_per_step",
                0,
                MAXIMUM_RETRIES_LIMIT,
            ),
            "verification_confidence_minimum": _integer(
                execution["verification_confidence_minimum"],
                "blueprint.execution_policy.verification_confidence_minimum",
                0,
                1000,
            ),
        },
        "audit_policy": {
            "trace_level": audit_trace_level,
            "hash_chain_required": _bool(audit["hash_chain_required"], "blueprint.audit_policy.hash_chain_required"),
        },
    }


def normalize_plan(document: Any) -> Dict[str, Any]:
    root = _mapping(document, "execution_plan")
    fields = {
        "schema_version",
        "execution_id",
        "request_id",
        "compilation_id",
        "prompt_packet_digest",
        "steps",
    }
    _fields(root, fields, fields, "execution_plan")
    if root["schema_version"] != PLAN_SCHEMA_VERSION:
        raise CoreError("SCHEMA_VERSION_ERROR", "Unsupported execution plan schema", "execution_plan.schema_version")
    steps = _list(root["steps"], "execution_plan.steps")
    if not steps:
        raise CoreError("VALUE_ERROR", "Execution plan requires at least one step", "execution_plan.steps")
    normalized_steps: List[Dict[str, Any]] = []
    identifiers = set()
    for index, raw in enumerate(steps):
        path = "execution_plan.steps[%d]" % index
        step = _mapping(raw, path)
        step_fields = {"step_id", "action", "arguments", "success_criteria"}
        _fields(step, step_fields, step_fields, path)
        step_id = _string(step["step_id"], path + ".step_id")
        if step_id in identifiers:
            raise CoreError("DUPLICATE_ID", "Step identifiers must be unique", path + ".step_id")
        identifiers.add(step_id)
        arguments = _mapping(step["arguments"], path + ".arguments")
        normalized_steps.append(
            {
                "step_id": step_id,
                "action": _string(step["action"], path + ".action"),
                "arguments": _json(arguments, path + ".arguments"),
                "success_criteria": _strings(step["success_criteria"], path + ".success_criteria", False),
            }
        )
    compilation_id = _string(root["compilation_id"], "execution_plan.compilation_id")
    packet_digest = _string(root["prompt_packet_digest"], "execution_plan.prompt_packet_digest")
    if re.fullmatch(r"sha256:[0-9a-f]{64}", compilation_id) is None:
        raise CoreError("VALUE_ERROR", "Invalid compilation identifier", "execution_plan.compilation_id")
    if re.fullmatch(r"sha256:[0-9a-f]{64}", packet_digest) is None:
        raise CoreError("VALUE_ERROR", "Invalid packet digest", "execution_plan.prompt_packet_digest")
    return {
        "schema_version": root["schema_version"],
        "execution_id": _string(root["execution_id"], "execution_plan.execution_id"),
        "request_id": _string(root["request_id"], "execution_plan.request_id"),
        "compilation_id": compilation_id,
        "prompt_packet_digest": packet_digest,
        "steps": normalized_steps,
    }
