"""Minimal governed, interruptible and verified AXIOM execution loop."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from .audit import AuditJournal
from .constants import (
    ALLOWED_SIDE_EFFECTS,
    CORE_VERSION,
    POLICY,
    RESULT_SCHEMA_VERSION,
    TRANSITIONS,
)
from .contracts import normalize_blueprint, normalize_json_value, normalize_plan, normalize_prompt_packet
from .control import ExecutionControl
from .errors import CoreError
from .registry import ActionRegistry, VerificationResult


def _digest(value: Any) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


class AgentCore:
    def __init__(self, registry: ActionRegistry) -> None:
        self.registry = registry

    def execute(
        self,
        prompt_packet: Any,
        blueprint: Any,
        execution_plan: Any,
        control: Optional[ExecutionControl] = None,
        audit_path: Optional[Path] = None,
        clock: Optional[Callable[[], str]] = None,
    ) -> Dict[str, Any]:
        control = control or ExecutionControl()
        raw_execution_id = "UNRESOLVED"
        if isinstance(execution_plan, dict) and isinstance(execution_plan.get("execution_id"), str):
            raw_execution_id = execution_plan["execution_id"].strip() or raw_execution_id
        try:
            journal = AuditJournal(
                raw_execution_id,
                path=audit_path,
                **({"clock": clock} if clock is not None else {}),
            )
        except CoreError as error:
            return self._audit_failure_result(raw_execution_id, error)

        state = "CREATED"
        cycles_used = 0
        step_results: List[Dict[str, Any]] = []

        def transition(target: str, event_type: str, details: Dict[str, Any]) -> None:
            nonlocal state
            if target not in TRANSITIONS[state]:
                raise CoreError(
                    "INVALID_STATE_TRANSITION",
                    "State transition is not authorized",
                    "%s->%s" % (state, target),
                )
            normalized_details = normalize_json_value(details, "audit.details")
            journal.append(target, event_type, normalized_details)
            state = target

        try:
            journal.append("CREATED", "EXECUTION_CREATED", {"agent_core_version": CORE_VERSION})
            transition("VALIDATING", "VALIDATION_STARTED", {})
            packet = normalize_prompt_packet(prompt_packet)
            agent = normalize_blueprint(blueprint)
            plan = normalize_plan(execution_plan)
            packet_source_digest = _digest(normalize_json_value(prompt_packet, "prompt_packet"))
            self._preflight(packet, agent, plan, packet_source_digest)
            transition(
                "VALIDATED",
                "CONTRACTS_VALIDATED",
                {
                    "request_id": packet["request_id"],
                    "compilation_id": packet["compilation_id"],
                    "prompt_packet_digest": packet_source_digest,
                    "blueprint_id": agent["blueprint_id"],
                    "plan_digest": _digest(plan),
                },
            )
            self._interrupt_if_requested(control, transition)
            transition(
                "PERCEIVING",
                "PERCEPTION_STARTED",
                {"objective": packet["agent_task_packet"]["objective"]},
            )
            self._interrupt_if_requested(control, transition)
            transition(
                "PERCEIVED",
                "CONTEXT_PERCEIVED",
                {
                    "risk_band": packet["agent_task_packet"]["risk_band"],
                    "allowed_actions": packet["agent_task_packet"]["allowed_actions"],
                    "stop_conditions": packet["agent_task_packet"]["stop_conditions"],
                },
            )
            transition("PLANNING", "PLAN_VALIDATION_STARTED", {"step_count": len(plan["steps"])})
            self._interrupt_if_requested(control, transition)
            transition(
                "PLANNED",
                "PLAN_ACCEPTED",
                {"step_ids": [step["step_id"] for step in plan["steps"]]},
            )

            context: Dict[str, Any] = {
                "request_id": packet["request_id"],
                "execution_id": plan["execution_id"],
                "objective": packet["agent_task_packet"]["objective"],
                "outputs": {},
                "last_output": None,
            }
            for step_index, step in enumerate(plan["steps"]):
                attempts = 0
                while True:
                    self._interrupt_if_requested(control, transition)
                    if cycles_used >= agent["execution_policy"]["max_cycles"]:
                        transition(
                            "ESCALATED",
                            "CYCLE_BUDGET_EXHAUSTED",
                            {"step_id": step["step_id"], "cycles_used": cycles_used},
                        )
                        return self._result(
                            state, "CYCLE_BUDGET_EXHAUSTED", packet, agent, plan, cycles_used, step_results, journal
                        )
                    action = self.registry.resolve(step["action"])
                    cycles_used += 1
                    attempts += 1
                    transition(
                        "ACTING",
                        "ACTION_STARTED",
                        {
                            "cycle": cycles_used,
                            "step_id": step["step_id"],
                            "action": action.name,
                            "attempt": attempts,
                            "arguments": step["arguments"],
                        },
                    )
                    control.checkpoint()
                    try:
                        raw_output = action.handler(copy.deepcopy(step["arguments"]), copy.deepcopy(context), control)
                        output = normalize_json_value(raw_output, "action_output")
                    except CoreError as error:
                        if error.code == "EXECUTION_INTERRUPTED":
                            transition(
                                "INTERRUPTED",
                                "ACTION_INTERRUPTED",
                                {"step_id": step["step_id"], "reason": error.message},
                            )
                            return self._result(
                                state, error.code, packet, agent, plan, cycles_used, step_results, journal, error
                            )
                        transition(
                            "FAILED",
                            "ACTION_FAILED",
                            {"step_id": step["step_id"], "error": error.to_dict()},
                        )
                        return self._result(
                            state, error.code, packet, agent, plan, cycles_used, step_results, journal, error
                        )
                    except Exception as error:
                        wrapped = CoreError("ACTION_RUNTIME_ERROR", "%s: %s" % (type(error).__name__, error))
                        transition(
                            "FAILED",
                            "ACTION_FAILED",
                            {"step_id": step["step_id"], "error": wrapped.to_dict()},
                        )
                        return self._result(
                            state, wrapped.code, packet, agent, plan, cycles_used, step_results, journal, wrapped
                        )

                    transition(
                        "VERIFYING",
                        "ACTION_COMPLETED_VERIFICATION_REQUIRED",
                        {"step_id": step["step_id"], "output": output, "output_digest": _digest(output)},
                    )
                    try:
                        control.checkpoint()
                        verification = action.verifier(
                            copy.deepcopy(step), copy.deepcopy(output), copy.deepcopy(context), control
                        )
                        if not isinstance(verification, VerificationResult):
                            raise CoreError(
                                "VERIFIER_CONTRACT_ERROR",
                                "Verifier must return VerificationResult",
                                step["step_id"],
                            )
                        verification_payload = normalize_json_value(verification.to_dict(), "verification_result")
                    except CoreError as error:
                        if error.code == "EXECUTION_INTERRUPTED":
                            transition(
                                "INTERRUPTED",
                                "VERIFICATION_INTERRUPTED",
                                {"step_id": step["step_id"], "reason": error.message},
                            )
                            return self._result(
                                state, error.code, packet, agent, plan, cycles_used, step_results, journal, error
                            )
                        transition(
                            "FAILED",
                            "VERIFICATION_FAILED",
                            {"step_id": step["step_id"], "error": error.to_dict()},
                        )
                        return self._result(
                            state, error.code, packet, agent, plan, cycles_used, step_results, journal, error
                        )
                    except Exception as error:
                        wrapped = CoreError("VERIFIER_RUNTIME_ERROR", "%s: %s" % (type(error).__name__, error))
                        transition(
                            "FAILED",
                            "VERIFICATION_FAILED",
                            {"step_id": step["step_id"], "error": wrapped.to_dict()},
                        )
                        return self._result(
                            state, wrapped.code, packet, agent, plan, cycles_used, step_results, journal, wrapped
                        )

                    journal.append(
                        "VERIFYING",
                        "VERIFICATION_RECORDED",
                        {"step_id": step["step_id"], "verification": verification_payload},
                    )
                    confidence_ok = (
                        verification.confidence_milli
                        >= agent["execution_policy"]["verification_confidence_minimum"]
                    )
                    if verification.status == "PASS" and confidence_ok:
                        step_result = {
                            "step_id": step["step_id"],
                            "action": action.name,
                            "attempts": attempts,
                            "output": output,
                            "verification": verification_payload,
                        }
                        step_results.append(step_result)
                        context["outputs"][step["step_id"]] = copy.deepcopy(output)
                        context["last_output"] = copy.deepcopy(output)
                        self._interrupt_if_requested(control, transition)
                        if step_index == len(plan["steps"]) - 1:
                            transition(
                                "COMPLETED",
                                "OBJECTIVE_EXECUTION_COMPLETED",
                                {"cycles_used": cycles_used, "verified_steps": len(step_results)},
                            )
                            return self._result(
                                state, "OBJECTIVE_REACHED", packet, agent, plan, cycles_used, step_results, journal
                            )
                        transition(
                            "PLANNED",
                            "NEXT_ACTION_READY",
                            {"completed_step_id": step["step_id"]},
                        )
                        break

                    retryable = verification.status == "RETRY" or (
                        verification.status == "PASS" and not confidence_ok
                    )
                    if retryable and attempts <= agent["execution_policy"]["max_retries_per_step"]:
                        transition(
                            "ADJUSTING",
                            "RETRY_AUTHORIZED",
                            {
                                "step_id": step["step_id"],
                                "attempt": attempts,
                                "verification_status": verification.status,
                                "confidence_ok": confidence_ok,
                            },
                        )
                        continue

                    if verification.status == "ESCALATE" or retryable:
                        transition(
                            "ESCALATED",
                            "VERIFICATION_ESCALATION",
                            {
                                "step_id": step["step_id"],
                                "verification": verification_payload,
                                "confidence_ok": confidence_ok,
                            },
                        )
                        return self._result(
                            state, "VERIFICATION_ESCALATION", packet, agent, plan, cycles_used, step_results, journal
                        )

                    transition(
                        "FAILED",
                        "VERIFICATION_REJECTED",
                        {"step_id": step["step_id"], "verification": verification_payload},
                    )
                    return self._result(
                        state, "VERIFICATION_REJECTED", packet, agent, plan, cycles_used, step_results, journal
                    )

        except CoreError as error:
            if error.code == "AUDIT_WRITE_ERROR":
                return self._audit_failure_result(
                    raw_execution_id, error, cycles_used, step_results, journal
                )
            if state == "VALIDATING":
                try:
                    transition("BLOCKED", "PREFLIGHT_BLOCKED", {"error": error.to_dict()})
                except CoreError as audit_error:
                    return self._audit_failure_result(
                        raw_execution_id, audit_error, cycles_used, step_results, journal
                    )
                return self._result(
                    state,
                    error.code,
                    locals().get("packet"),
                    locals().get("agent"),
                    locals().get("plan"),
                    cycles_used,
                    step_results,
                    journal,
                    error,
                )
            if error.code == "EXECUTION_INTERRUPTED" and state not in {"INTERRUPTED", "FAILED"}:
                try:
                    transition("INTERRUPTED", "EXECUTION_INTERRUPTED", {"reason": error.message})
                except CoreError as audit_error:
                    return self._audit_failure_result(
                        raw_execution_id, audit_error, cycles_used, step_results, journal
                    )
                return self._result(
                    state, error.code, packet, agent, plan, cycles_used, step_results, journal, error
                )
            try:
                if "FAILED" in TRANSITIONS[state]:
                    transition("FAILED", "CORE_FAILED", {"error": error.to_dict()})
            except CoreError as audit_error:
                return self._audit_failure_result(
                    raw_execution_id, audit_error, cycles_used, step_results, journal
                )
            return self._result(
                state,
                error.code,
                locals().get("packet"),
                locals().get("agent"),
                locals().get("plan"),
                cycles_used,
                step_results,
                journal,
                error,
            )

    def _interrupt_if_requested(self, control: ExecutionControl, transition: Callable[..., None]) -> None:
        if control.interrupted:
            transition("INTERRUPTED", "EXTERNAL_INTERRUPT_ACCEPTED", {"reason": control.reason})
            raise CoreError("EXECUTION_INTERRUPTED", control.reason)

    def _preflight(
        self,
        packet: Dict[str, Any],
        agent: Dict[str, Any],
        plan: Dict[str, Any],
        packet_source_digest: str,
    ) -> None:
        preconditions = POLICY["release_preconditions"]
        if packet["status"] not in preconditions["prompt_statuses"]:
            raise CoreError("PROMPT_RELEASE_BLOCKED", "Prompt Kernel status forbids execution", "status")
        if packet["release"]["status"] not in preconditions["release_statuses"]:
            raise CoreError("PROMPT_RELEASE_BLOCKED", "Prompt Kernel release forbids execution", "release.status")
        if preconditions["automation_eligible_required"] and not packet["release"]["automation_eligible"]:
            raise CoreError("AUTOMATION_NOT_ELIGIBLE", "Prompt Kernel did not authorize automation", "release")
        if preconditions["review_required_must_be_false"] and packet["release"]["review_required"]:
            raise CoreError("HUMAN_REVIEW_REQUIRED", "Human review must occur before execution", "release")
        if plan["request_id"] != packet["request_id"]:
            raise CoreError("REQUEST_ID_MISMATCH", "Plan and Prompt Kernel request identifiers differ")
        if plan["compilation_id"] != packet["compilation_id"]:
            raise CoreError("COMPILATION_ID_MISMATCH", "Plan and Prompt Kernel compilation identifiers differ")
        if plan["prompt_packet_digest"] != packet_source_digest:
            raise CoreError("PROMPT_PACKET_DIGEST_MISMATCH", "Plan is not bound to the supplied Prompt Kernel packet")
        if not agent["audit_policy"]["hash_chain_required"]:
            raise CoreError("AUDIT_POLICY_REJECTED", "Hash-chained audit is mandatory")
        if len(plan["steps"]) > agent["execution_policy"]["max_cycles"]:
            raise CoreError("PLAN_EXCEEDS_CYCLE_BUDGET", "Plan cannot fit within the cycle budget")

        allowed = set(packet["agent_task_packet"]["allowed_actions"])
        whitelist = set(agent["actions_whitelist"])
        forbidden = set(packet["agent_task_packet"]["forbidden_actions"]) | set(agent["actions_blacklist"])
        for step in plan["steps"]:
            action_name = step["action"]
            if action_name in forbidden:
                raise CoreError("ACTION_FORBIDDEN", "Planned action is forbidden", action_name)
            if action_name not in allowed or action_name not in whitelist:
                raise CoreError("ACTION_NOT_WHITELISTED", "Planned action is not allowed by both contracts", action_name)
            action = self.registry.resolve(action_name)
            if action.side_effect not in ALLOWED_SIDE_EFFECTS:
                raise CoreError(
                    "SIDE_EFFECT_CLASS_BLOCKED",
                    "Action side-effect class is forbidden in Agent Core v0.1",
                    action_name,
                )

    def _result(
        self,
        state: str,
        reason: str,
        packet: Any,
        agent: Any,
        plan: Any,
        cycles_used: int,
        step_results: List[Dict[str, Any]],
        journal: AuditJournal,
        error: Optional[CoreError] = None,
    ) -> Dict[str, Any]:
        events = journal.events()
        return {
            "schema_version": RESULT_SCHEMA_VERSION,
            "status": state,
            "reason": reason,
            "execution_id": plan["execution_id"] if isinstance(plan, dict) else journal.execution_id,
            "request_id": packet["request_id"] if isinstance(packet, dict) else None,
            "agent_id": agent["agent_id"] if isinstance(agent, dict) else None,
            "agent_core_version": CORE_VERSION,
            "cycles_used": cycles_used,
            "verified_steps": copy.deepcopy(step_results),
            "error": error.to_dict() if error else None,
            "audit": {
                "event_count": len(events),
                "final_hash": journal.final_hash(),
                "chain_verified": AuditJournal.verify(events),
                "events": events,
            },
        }

    def _audit_failure_result(
        self,
        execution_id: str,
        error: CoreError,
        cycles_used: int = 0,
        step_results: Optional[List[Dict[str, Any]]] = None,
        journal: Optional[AuditJournal] = None,
    ) -> Dict[str, Any]:
        events = journal.events() if journal is not None else []
        return {
            "schema_version": RESULT_SCHEMA_VERSION,
            "status": "FAILED",
            "reason": "AUDIT_FAILURE",
            "execution_id": execution_id,
            "request_id": None,
            "agent_id": None,
            "agent_core_version": CORE_VERSION,
            "cycles_used": cycles_used,
            "verified_steps": copy.deepcopy(step_results or []),
            "error": error.to_dict(),
            "audit": {
                "event_count": len(events),
                "final_hash": journal.final_hash() if journal is not None else None,
                "chain_verified": AuditJournal.verify(events) if events else False,
                "events": events,
            },
        }
