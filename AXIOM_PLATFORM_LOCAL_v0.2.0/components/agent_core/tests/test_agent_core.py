from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from axiom_agent_core import (
    ActionDefinition,
    ActionRegistry,
    AgentCore,
    ExecutionControl,
    VerificationResult,
)
from axiom_agent_core.audit import AuditJournal
from axiom_agent_core.cli import main as cli_main
from axiom_agent_core.errors import CoreError
from axiom_agent_core.local_tools import build_local_registry
from tests.fixtures import bind, blueprint, clone_all, plan, prompt_packet, single_action_contract


FIXED_CLOCK = lambda: "2026-08-21T00:00:00Z"


def pass_verifier(step, output, context, control):
    return VerificationResult("PASS", {"checked": True}, 1000, "Verified.")


class ExecutionTests(unittest.TestCase):
    def run_default(self, **kwargs):
        return AgentCore(build_local_registry()).execute(
            prompt_packet(), blueprint(), plan(), clock=FIXED_CLOCK, **kwargs
        )

    def test_two_step_plan_completes(self) -> None:
        result = self.run_default()
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["cycles_used"], 2)
        self.assertEqual(len(result["verified_steps"]), 2)
        self.assertTrue(result["audit"]["chain_verified"])

    def test_every_started_action_has_verification(self) -> None:
        result = self.run_default()
        event_types = [item["event_type"] for item in result["audit"]["events"]]
        self.assertEqual(event_types.count("ACTION_STARTED"), 2)
        self.assertEqual(event_types.count("VERIFICATION_RECORDED"), 2)
        for index, event_type in enumerate(event_types):
            if event_type == "ACTION_STARTED":
                self.assertIn("ACTION_COMPLETED_VERIFICATION_REQUIRED", event_types[index + 1 :])

    def test_fixed_clock_execution_is_deterministic(self) -> None:
        self.assertEqual(self.run_default(), self.run_default())

    def test_inputs_are_not_mutated(self) -> None:
        packet, agent, execution = clone_all()
        before = copy.deepcopy((packet, agent, execution))
        AgentCore(build_local_registry()).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual((packet, agent, execution), before)

    def test_prompt_block_prevents_execution(self) -> None:
        packet, agent, execution = clone_all()
        packet["status"] = "BLOCK"
        packet["release"]["status"] = "BLOCK"
        packet["release"]["automation_eligible"] = False
        result = AgentCore(build_local_registry()).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reason"], "PROMPT_RELEASE_BLOCKED")
        self.assertEqual(result["cycles_used"], 0)

    def test_human_review_requirement_prevents_execution(self) -> None:
        packet, agent, execution = clone_all()
        packet["release"]["review_required"] = True
        packet["agent_interface"]["guardrails_packet"]["review_required"] = True
        result = AgentCore(build_local_registry()).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reason"], "HUMAN_REVIEW_REQUIRED")

    def test_forbidden_action_is_blocked_before_execution(self) -> None:
        packet, agent, execution = clone_all()
        agent["actions_blacklist"] = []
        agent["actions_whitelist"].append("PUBLISH_EXTERNAL")
        execution["steps"] = [
            {
                "step_id": "STEP-X",
                "action": "PUBLISH_EXTERNAL",
                "arguments": {},
                "success_criteria": ["Must never execute"],
            }
        ]
        result = AgentCore(build_local_registry()).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reason"], "ACTION_FORBIDDEN")
        self.assertEqual(result["cycles_used"], 0)

    def test_action_must_be_whitelisted_by_both_contracts(self) -> None:
        packet, agent, execution = clone_all()
        agent["actions_whitelist"] = ["GENERATE_LOCAL_DRAFT"]
        result = AgentCore(build_local_registry()).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["reason"], "ACTION_NOT_WHITELISTED")

    def test_request_identifier_must_match(self) -> None:
        packet, agent, execution = clone_all()
        execution["request_id"] = "OTHER"
        result = AgentCore(build_local_registry()).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["reason"], "REQUEST_ID_MISMATCH")

    def test_compilation_identifier_must_match(self) -> None:
        packet, agent, execution = clone_all()
        execution["compilation_id"] = "sha256:" + "1" * 64
        result = AgentCore(build_local_registry()).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["reason"], "COMPILATION_ID_MISMATCH")

    def test_packet_tampering_breaks_plan_binding(self) -> None:
        packet, agent, execution = clone_all()
        packet["agent_interface"]["agent_task_packet"]["objective"] = "Tampered objective."
        result = AgentCore(build_local_registry()).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["reason"], "PROMPT_PACKET_DIGEST_MISMATCH")

    def test_rebound_packet_can_pass_digest_check(self) -> None:
        packet, agent, execution = clone_all()
        packet["agent_interface"]["agent_task_packet"]["objective"] = "Produce the same governed local note."
        bind(packet, execution)
        result = AgentCore(build_local_registry()).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["status"], "COMPLETED")

    def test_external_side_effect_class_is_blocked(self) -> None:
        packet, agent, execution = single_action_contract("EXTERNAL_ACTION")
        registry = ActionRegistry()
        registry.register(
            ActionDefinition("EXTERNAL_ACTION", lambda a, c, x: {}, pass_verifier, "EXTERNAL")
        )
        result = AgentCore(registry).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reason"], "SIDE_EFFECT_CLASS_BLOCKED")

    def test_unregistered_action_is_blocked(self) -> None:
        packet, agent, execution = single_action_contract("UNKNOWN_ACTION")
        result = AgentCore(ActionRegistry()).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reason"], "ACTION_NOT_REGISTERED")

    def test_interrupt_before_first_action_is_terminal(self) -> None:
        control = ExecutionControl()
        control.interrupt("operator_stop")
        result = self.run_default(control=control)
        self.assertEqual(result["status"], "INTERRUPTED")
        self.assertEqual(result["cycles_used"], 0)

    def test_action_can_cooperatively_accept_interrupt(self) -> None:
        packet, agent, execution = single_action_contract("COOPERATIVE_STOP")

        def handler(arguments, context, control):
            control.interrupt("stop_inside_action")
            control.checkpoint()

        registry = ActionRegistry()
        registry.register(ActionDefinition("COOPERATIVE_STOP", handler, pass_verifier))
        result = AgentCore(registry).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["status"], "INTERRUPTED")
        self.assertEqual(result["cycles_used"], 1)
        self.assertEqual(len(result["verified_steps"]), 0)

    def test_verification_failure_fails_closed(self) -> None:
        packet, agent, execution = single_action_contract("FAIL_VERIFY")

        def verifier(step, output, context, control):
            return VerificationResult("FAIL", {"checked": False}, 0, "Rejected.")

        registry = ActionRegistry()
        registry.register(ActionDefinition("FAIL_VERIFY", lambda a, c, x: {"value": 1}, verifier))
        result = AgentCore(registry).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(result["reason"], "VERIFICATION_REJECTED")

    def test_retry_then_pass_consumes_two_cycles(self) -> None:
        packet, agent, execution = single_action_contract("RETRY_THEN_PASS")
        calls = {"count": 0}

        def verifier(step, output, context, control):
            calls["count"] += 1
            status = "RETRY" if calls["count"] == 1 else "PASS"
            return VerificationResult(status, {"call": calls["count"]}, 1000, "Controlled retry.")

        registry = ActionRegistry()
        registry.register(ActionDefinition("RETRY_THEN_PASS", lambda a, c, x: {"value": 1}, verifier))
        result = AgentCore(registry).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["cycles_used"], 2)
        self.assertEqual(result["verified_steps"][0]["attempts"], 2)

    def test_cycle_budget_exhaustion_escalates(self) -> None:
        packet, agent, execution = single_action_contract("ALWAYS_RETRY")
        agent["execution_policy"].update(max_cycles=1, max_retries_per_step=1)

        def verifier(step, output, context, control):
            return VerificationResult("RETRY", {}, 1000, "Retry requested.")

        registry = ActionRegistry()
        registry.register(ActionDefinition("ALWAYS_RETRY", lambda a, c, x: {}, verifier))
        result = AgentCore(registry).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["status"], "ESCALATED")
        self.assertEqual(result["reason"], "CYCLE_BUDGET_EXHAUSTED")

    def test_low_confidence_eventually_escalates(self) -> None:
        packet, agent, execution = single_action_contract("LOW_CONFIDENCE")

        def verifier(step, output, context, control):
            return VerificationResult("PASS", {}, 100, "Structurally valid but weak confidence.")

        registry = ActionRegistry()
        registry.register(ActionDefinition("LOW_CONFIDENCE", lambda a, c, x: {}, verifier))
        result = AgentCore(registry).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["status"], "ESCALATED")
        self.assertEqual(result["reason"], "VERIFICATION_ESCALATION")

    def test_invalid_action_output_fails_closed(self) -> None:
        packet, agent, execution = single_action_contract("INVALID_OUTPUT")
        registry = ActionRegistry()
        registry.register(ActionDefinition("INVALID_OUTPUT", lambda a, c, x: {1, 2}, pass_verifier))
        result = AgentCore(registry).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(result["reason"], "JSON_VALUE_ERROR")

    def test_invalid_verifier_return_fails_closed(self) -> None:
        packet, agent, execution = single_action_contract("BAD_VERIFIER")
        registry = ActionRegistry()
        registry.register(ActionDefinition("BAD_VERIFIER", lambda a, c, x: {}, lambda s, o, c, x: {}))
        result = AgentCore(registry).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(result["reason"], "VERIFIER_CONTRACT_ERROR")

    def test_interrupt_before_verification_is_terminal(self) -> None:
        packet, agent, execution = single_action_contract("STOP_BEFORE_VERIFY")

        def handler(arguments, context, control):
            control.interrupt("stop_before_verification")
            return {"value": 1}

        registry = ActionRegistry()
        registry.register(ActionDefinition("STOP_BEFORE_VERIFY", handler, pass_verifier))
        result = AgentCore(registry).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["status"], "INTERRUPTED")
        self.assertEqual(result["reason"], "EXECUTION_INTERRUPTED")


class AuditTests(unittest.TestCase):
    def test_audit_file_matches_returned_chain(self) -> None:
        with tempfile.TemporaryDirectory() as holder:
            path = Path(holder) / "audit.jsonl"
            result = AgentCore(build_local_registry()).execute(
                prompt_packet(), blueprint(), plan(), audit_path=path, clock=FIXED_CLOCK
            )
            events = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(events, result["audit"]["events"])
        self.assertTrue(AuditJournal.verify(events))

    def test_tampered_audit_chain_is_rejected(self) -> None:
        result = AgentCore(build_local_registry()).execute(
            prompt_packet(), blueprint(), plan(), clock=FIXED_CLOCK
        )
        events = copy.deepcopy(result["audit"]["events"])
        events[4]["details"]["risk_band"] = "CRITICAL"
        self.assertFalse(AuditJournal.verify(events))

    def test_malformed_audit_chain_is_rejected_without_exception(self) -> None:
        self.assertFalse(AuditJournal.verify([{"event_index": 0, "details": {1, 2}}]))

    def test_nonempty_audit_path_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as holder:
            path = Path(holder) / "audit.jsonl"
            path.write_text("existing\n", encoding="utf-8")
            result = AgentCore(build_local_registry()).execute(
                prompt_packet(), blueprint(), plan(), audit_path=path, clock=FIXED_CLOCK
            )
        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(result["reason"], "AUDIT_FAILURE")
        self.assertEqual(result["error"]["code"], "AUDIT_PATH_NOT_EMPTY")

    def test_audit_write_failure_stops_execution(self) -> None:
        with tempfile.TemporaryDirectory() as holder:
            parent_file = Path(holder) / "not_a_directory"
            parent_file.write_text("x", encoding="utf-8")
            result = AgentCore(build_local_registry()).execute(
                prompt_packet(), blueprint(), plan(), audit_path=parent_file / "audit.jsonl", clock=FIXED_CLOCK
            )
        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(result["reason"], "AUDIT_FAILURE")
        self.assertEqual(result["cycles_used"], 0)

    def test_midrun_audit_failure_preserves_prior_events(self) -> None:
        calls = {"count": 0}

        def failing_clock():
            calls["count"] += 1
            return "2026-08-21T00:00:00Z" if calls["count"] <= 5 else ""

        result = AgentCore(build_local_registry()).execute(
            prompt_packet(), blueprint(), plan(), clock=failing_clock
        )
        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(result["reason"], "AUDIT_FAILURE")
        self.assertEqual(result["audit"]["event_count"], 5)
        self.assertTrue(result["audit"]["chain_verified"])


class ContractTests(unittest.TestCase):
    def test_missing_blueprint_field_is_blocked(self) -> None:
        packet, agent, execution = clone_all()
        del agent["mission_statement"]
        result = AgentCore(build_local_registry()).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reason"], "MISSING_FIELD")

    def test_duplicate_step_identifier_is_blocked(self) -> None:
        packet, agent, execution = clone_all()
        execution["steps"][1]["step_id"] = execution["steps"][0]["step_id"]
        result = AgentCore(build_local_registry()).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["reason"], "DUPLICATE_ID")

    def test_plan_larger_than_budget_is_blocked(self) -> None:
        packet, agent, execution = clone_all()
        agent["execution_policy"]["max_cycles"] = 1
        result = AgentCore(build_local_registry()).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["reason"], "PLAN_EXCEEDS_CYCLE_BUDGET")

    def test_hash_chain_cannot_be_disabled(self) -> None:
        packet, agent, execution = clone_all()
        agent["audit_policy"]["hash_chain_required"] = False
        result = AgentCore(build_local_registry()).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["reason"], "AUDIT_POLICY_REJECTED")

    def test_guardrail_and_release_review_must_agree(self) -> None:
        packet, agent, execution = clone_all()
        packet["agent_interface"]["guardrails_packet"]["review_required"] = True
        bind(packet, execution)
        result = AgentCore(build_local_registry()).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["reason"], "PACKET_CONSISTENCY_ERROR")

    def test_prompt_and_release_status_must_agree(self) -> None:
        packet, agent, execution = clone_all()
        packet["status"] = "PASS_WITH_LIMITS"
        bind(packet, execution)
        result = AgentCore(build_local_registry()).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["reason"], "PACKET_CONSISTENCY_ERROR")

    def test_fail_safe_behavior_cannot_be_weakened(self) -> None:
        packet, agent, execution = clone_all()
        packet["agent_interface"]["verification_packet"]["fail_safe_behavior"] = "CONTINUE"
        bind(packet, execution)
        result = AgentCore(build_local_registry()).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["reason"], "PACKET_CONSISTENCY_ERROR")

    def test_prompt_confidence_threshold_is_not_silently_accepted(self) -> None:
        packet, agent, execution = clone_all()
        packet["agent_interface"]["verification_packet"]["confidence_threshold"] = 0.5
        bind(packet, execution)
        result = AgentCore(build_local_registry()).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["reason"], "PACKET_CONSISTENCY_ERROR")

    def test_unknown_blueprint_trace_level_is_blocked(self) -> None:
        packet, agent, execution = clone_all()
        agent["audit_policy"]["trace_level"] = "EVERYTHING"
        result = AgentCore(build_local_registry()).execute(packet, agent, execution, clock=FIXED_CLOCK)
        self.assertEqual(result["reason"], "ENUM_ERROR")

    def test_invalid_action_identifier_is_rejected_at_registration(self) -> None:
        with self.assertRaises(ValueError):
            ActionDefinition("bad action", lambda a, c, x: {}, pass_verifier)

    def test_duplicate_registry_action_is_rejected(self) -> None:
        registry = ActionRegistry()
        action = ActionDefinition("ACTION", lambda a, c, x: {}, pass_verifier)
        registry.register(action)
        with self.assertRaises(CoreError):
            registry.register(action)

    def test_verification_confidence_must_be_an_integer(self) -> None:
        with self.assertRaises(ValueError):
            VerificationResult("PASS", {}, 1.5, "Invalid confidence type.")


class CliTests(unittest.TestCase):
    def test_cli_writes_result_and_audit(self) -> None:
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as holder:
            output = Path(holder) / "result.json"
            audit = Path(holder) / "audit.jsonl"
            code = cli_main(
                [
                    str(root / "examples" / "prompt_kernel_packet.json"),
                    str(root / "examples" / "local_note_blueprint.json"),
                    str(root / "examples" / "local_note_plan.json"),
                    "--output",
                    str(output),
                    "--audit",
                    str(audit),
                ]
            )
            result = json.loads(output.read_text(encoding="utf-8"))
            events = [json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertTrue(AuditJournal.verify(events))

    def test_cli_invalid_json_is_blocked(self) -> None:
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as holder:
            invalid = Path(holder) / "invalid.json"
            invalid.write_text("{", encoding="utf-8")
            output = Path(holder) / "result.json"
            code = cli_main(
                [
                    str(invalid),
                    str(root / "examples" / "local_note_blueprint.json"),
                    str(root / "examples" / "local_note_plan.json"),
                    "--output",
                    str(output),
                ]
            )
            result = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(code, 3)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reason"], "INVALID_JSON")


if __name__ == "__main__":
    unittest.main()
