from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from axiom_stack import (
    ROOT,
    build_execution_plan,
    canonical_digest,
    derive_governance_category,
    governance_case,
    run_stack,
)


def load(name):
    return json.loads((ROOT / "examples" / name).read_text(encoding="utf-8"))


def records():
    return [
        {"source_id": "SRC-1", "fact": "Prompt Kernel compiled the task."},
        {"source_id": "SRC-2", "fact": "Agent Core verified each action."},
    ]


class StackTests(unittest.TestCase):
    def run_valid(self, **kwargs):
        return run_stack(load("prompt_contract.json"), load("agent_blueprint.json"), records(), **kwargs)

    def test_end_to_end_stack_passes(self):
        result = self.run_valid()
        self.assertEqual(result["status"], "PASS")

    def test_prompt_kernel_is_first_real_stage(self):
        result = self.run_valid()
        self.assertEqual(result["prompt_kernel"]["status"], "PASS")
        self.assertTrue(result["prompt_kernel"]["release"]["automation_eligible"])

    def test_agent_core_consumes_full_prompt_output(self):
        result = self.run_valid()
        self.assertIn("risk_assessment", result["prompt_kernel"])
        self.assertEqual(result["agent_core"]["status"], "COMPLETED")

    def test_plan_is_bound_to_compiled_packet(self):
        result = self.run_valid()
        plan = result["execution_plan"]
        packet = result["prompt_kernel"]
        self.assertEqual(plan["compilation_id"], packet["compilation_id"])
        self.assertEqual(plan["prompt_packet_digest"], canonical_digest(packet))

    def test_every_action_is_verified(self):
        result = self.run_valid()
        self.assertEqual(result["agent_core"]["cycles_used"], 2)
        self.assertEqual(len(result["agent_core"]["verified_steps"]), 2)

    def test_source_facts_survive_to_final_note(self):
        result = self.run_valid()
        content = result["agent_core"]["verified_steps"][-1]["output"]["content"]
        for item in records():
            self.assertIn("[%s] %s" % (item["source_id"], item["fact"]), content)

    def test_agent_audit_chain_is_verified(self):
        result = self.run_valid()
        self.assertTrue(result["integrity"]["agent_audit_chain_verified"])

    def test_governance_kernel_allows_verified_completion(self):
        result = self.run_valid()
        governance = result["governance_kernel"]
        self.assertEqual(governance["runtime_status"], "SUCCESS")
        self.assertEqual(governance["decision"], "ALLOW")
        self.assertEqual(governance["components"]["RC-002"]["validation_status"], "PASS")

    def test_fixed_run_is_deterministic(self):
        self.assertEqual(self.run_valid(), self.run_valid())

    def test_invalid_prompt_contract_stops_at_prompt_kernel(self):
        prompt = load("prompt_contract.json")
        del prompt["prompt_contract"]["task"]
        result = run_stack(prompt, load("agent_blueprint.json"), records())
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["stopped_at"], "PROMPT_KERNEL")

    def test_invalid_records_fail_closed_and_governance_blocks(self):
        result = run_stack(
            load("prompt_contract.json"),
            load("agent_blueprint.json"),
            [{"source_id": "SRC-1", "wrong": "field"}],
        )
        self.assertEqual(result["status"], "SAFE_STOP")
        self.assertEqual(result["agent_core"]["status"], "FAILED")
        self.assertEqual(result["governance_kernel"]["decision"], "BLOCK")

    def test_governance_category_mapping_is_fail_closed(self):
        self.assertEqual(derive_governance_category({"status": "FAILED"}), "BLOCK")
        self.assertEqual(derive_governance_category({"status": "UNKNOWN"}), "BLOCK")

    def test_interruption_maps_to_review(self):
        self.assertEqual(derive_governance_category({"status": "INTERRUPTED"}), "REVIEW")
        self.assertEqual(derive_governance_category({"status": "ESCALATED"}), "REVIEW")

    def test_completed_without_valid_audit_is_blocked(self):
        result = {"status": "COMPLETED", "verified_steps": [{}], "audit": {"chain_verified": False}}
        self.assertEqual(derive_governance_category(result), "BLOCK")

    def test_governance_case_binds_agent_result_digest(self):
        agent = {"execution_id": "E-1", "status": "FAILED", "audit": {}, "verified_steps": []}
        case = governance_case(agent)
        self.assertEqual(case["metadata"]["agent_result_digest"], canonical_digest(agent))

    def test_all_three_persistent_evidence_files_are_written(self):
        with tempfile.TemporaryDirectory() as holder:
            root = Path(holder)
            result = self.run_valid(
                agent_audit_path=root / "agent.jsonl",
                governance_report_path=root / "governance.json",
                governance_audit_path=root / "governance.jsonl",
            )
            self.assertEqual(result["status"], "PASS")
            self.assertTrue((root / "agent.jsonl").is_file())
            self.assertTrue((root / "governance.json").is_file())
            self.assertTrue((root / "governance.jsonl").is_file())


if __name__ == "__main__":
    unittest.main()
