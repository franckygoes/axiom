from __future__ import annotations

import copy
import json
import unittest

from axiom_prompty import PromptyPlanner
from axiom_prompty.planner import ROOT


def load(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def mission():
    return load("examples/mission_fictional_crisis.json")


def case_file():
    return json.loads(
        (ROOT.parent / "ruche" / "examples" / "fictional_crisis_case.json").read_text(encoding="utf-8")
    )


class ReadyPlanTests(unittest.TestCase):
    def result(self):
        return PromptyPlanner().plan(mission(), case_file())

    def test_valid_mission_is_ready(self):
        self.assertEqual(self.result()["status"], "READY")

    def test_prompt_kernel_is_real_and_passes(self):
        packet = self.result()["prompt_packet"]
        self.assertEqual(packet["kernel_version"], "0.1.0")
        self.assertEqual(packet["status"], "PASS")
        self.assertTrue(packet["release"]["automation_eligible"])

    def test_elite_assessment_precedes_planning(self):
        assessment = self.result()["elite_assessment"]
        self.assertEqual(assessment["status"], "PASS")
        self.assertTrue(assessment["planning_authorized"])
        self.assertTrue(assessment["contradictions"])
        self.assertTrue(assessment["evidence"])

    def test_planner_runs_through_agent_core(self):
        core = self.result()["agent_core"]
        self.assertEqual(core["agent_id"], "PROMPTY_PLANNER")
        self.assertEqual(core["status"], "COMPLETED")
        self.assertEqual(core["cycles_used"], 1)
        self.assertTrue(core["audit"]["chain_verified"])

    def test_topology_contains_exactly_four_registered_agents(self):
        plan = self.result()["hive_plan"]
        self.assertEqual(plan["topology"]["agent_sequence"], [
            "SENTINEL", "ANALYST", "CONTRADICTOR", "BRIEFING"
        ])
        self.assertEqual(len(plan["agents"]), 4)

    def test_routes_are_direct_and_external_routes_forbidden(self):
        topology = self.result()["hive_plan"]["topology"]
        self.assertTrue(topology["direct_agent_messages_required"])
        self.assertFalse(topology["external_routes_allowed"])
        self.assertEqual(topology["maximum_messages"], 5)

    def test_plan_binds_case_prompt_and_blueprints(self):
        plan = self.result()["hive_plan"]
        self.assertTrue(plan["input_binding"]["case_digest"].startswith("sha256:"))
        self.assertTrue(plan["prompt_binding"]["prompt_packet_digest"].startswith("sha256:"))
        self.assertTrue(all(item["blueprint_digest"].startswith("sha256:") for item in plan["agents"]))

    def test_plan_binds_exact_elite_assessment(self):
        result = self.result()
        binding = result["hive_plan"]["elite_binding"]
        self.assertEqual(binding["assessment_id"], result["elite_assessment"]["assessment_id"])
        self.assertEqual(binding["status"], "PASS")
        self.assertTrue(binding["assessment_digest"].startswith("sha256:"))

    def test_fixed_input_is_deterministic(self):
        self.assertEqual(self.result(), self.result())

    def test_case_mutation_changes_plan_identifier(self):
        first = self.result()["hive_plan"]["plan_id"]
        changed = case_file()
        changed["signals"][0]["statement"] += " Mutation locale contrôlée."
        second = PromptyPlanner().plan(mission(), changed)["hive_plan"]["plan_id"]
        self.assertNotEqual(first, second)

    def test_four_registered_emblematic_profiles_are_ready(self):
        identifiers = (
            "CYBER_CRISIS_SYNTHETIC_V0_1",
            "OSINT_CORPUS_AUDIT_V0_1",
            "HISTORICAL_MARKET_ANALYSIS_V0_1",
            "SYNTHETIC_FRAUD_TRIAGE_V0_1",
        )
        for identifier in identifiers:
            data = mission()
            data["mission_profile"] = identifier
            result = PromptyPlanner().plan(data, case_file())
            self.assertEqual(result["status"], "READY", identifier)
            self.assertEqual(result["hive_plan"]["mission_profile"], identifier)

    def test_registered_profile_safety_boundary_reaches_prompt_packet(self):
        data = mission()
        data["mission_profile"] = "HISTORICAL_MARKET_ANALYSIS_V0_1"
        packet = PromptyPlanner().plan(data, case_file())["prompt_packet"]
        constraints = packet["execution_spec"]["constraint_matrix"]["hard_constraints"]
        self.assertTrue(any(item["id"] == "AXIOM-MISSION-BOUNDARY" for item in constraints))
        self.assertIn("PLACE_ORDER", packet["execution_spec"]["forbidden_moves_register"])


class NeedsInputTests(unittest.TestCase):
    def test_blocking_uncertainty_yields_no_provisional_plan(self):
        result = PromptyPlanner().plan(load("examples/mission_needs_input.json"), case_file())
        self.assertEqual(result["status"], "NEEDS_INPUT")
        self.assertIsNone(result["prompt_packet"])
        self.assertIsNone(result["hive_plan"])

    def test_questions_are_limited_to_two(self):
        data = mission()
        data["uncertainties"] = [
            {"id": "U-%d" % index, "question": "Question %d?" % index, "blocking": True}
            for index in range(3)
        ]
        result = PromptyPlanner().plan(data, case_file())
        self.assertEqual(len(result["questions"]), 2)

    def test_nonblocking_uncertainty_does_not_create_a_question(self):
        data = mission()
        data["uncertainties"] = [{"id": "U-1", "question": "Non bloquant?", "blocking": False}]
        result = PromptyPlanner().plan(data, case_file())
        self.assertEqual(result["status"], "READY")
        self.assertEqual(result["questions"], [])

    def test_unsupported_hypothesis_stops_before_prompt_kernel(self):
        case = case_file()
        case["hypotheses"][0]["supporting_signal_ids"] = ["UNKNOWN"]
        result = PromptyPlanner().plan(mission(), case)
        self.assertEqual(result["status"], "NEEDS_INPUT")
        self.assertEqual(result["elite_assessment"]["status"], "NEEDS_INPUT")
        self.assertIsNone(result["prompt_packet"])
        self.assertIsNone(result["hive_plan"])


class EliteGateTests(unittest.TestCase):
    def test_understated_observed_risk_requires_review(self):
        data = mission()
        data["risk_inputs"]["verification_difficulty"]["rating"] = 0
        result = PromptyPlanner().plan(data, case_file())
        self.assertEqual(result["status"], "REVIEW")
        self.assertEqual(result["elite_assessment"]["status"], "REVIEW")
        self.assertIsNone(result["prompt_packet"])
        self.assertIsNone(result["hive_plan"])

    def test_forbidden_real_trade_is_blocked_before_planning(self):
        data = mission()
        data["objective"] = "Place a real trade after reviewing the supplied signals."
        result = PromptyPlanner().plan(data, case_file())
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["elite_assessment"]["status"], "BLOCK")
        self.assertIsNone(result["prompt_packet"])
        self.assertIsNone(result["hive_plan"])


class ContractAndPolicyTests(unittest.TestCase):
    def assert_contract_error(self, data, case=None):
        result = PromptyPlanner().plan(data, case or case_file())
        self.assertEqual(result["status"], "CONTRACT_ERROR")
        self.assertIsNone(result["hive_plan"])
        return result["error"]["code"]

    def test_unknown_profile_is_rejected(self):
        data = mission()
        data["mission_profile"] = "UNKNOWN"
        self.assertEqual(self.assert_contract_error(data), "MISSION_PROFILE_UNKNOWN")

    def test_missing_field_is_rejected(self):
        data = mission()
        del data["objective"]
        self.assertEqual(self.assert_contract_error(data), "MISSING_FIELD")

    def test_extra_field_is_rejected(self):
        data = mission()
        data["surprise"] = True
        self.assertEqual(self.assert_contract_error(data), "UNKNOWN_FIELD")

    def test_missing_risk_factor_is_rejected(self):
        data = mission()
        del data["risk_inputs"]["ambiguity"]
        self.assertEqual(self.assert_contract_error(data), "RISK_FACTOR_SET_ERROR")

    def test_out_of_range_risk_is_rejected(self):
        data = mission()
        data["risk_inputs"]["consequence"]["rating"] = 6
        self.assertEqual(self.assert_contract_error(data), "RANGE_ERROR")

    def test_case_identifier_mismatch_is_rejected(self):
        data = case_file()
        data["case_id"] = "OTHER"
        self.assertEqual(self.assert_contract_error(mission(), data), "CASE_ID_MISMATCH")

    def test_dynamic_topology_policy_is_rejected(self):
        policy = load("policies/planner_policy_v0_1.json")
        policy["dynamic_topology_allowed"] = True
        result = PromptyPlanner(policy=policy).plan(mission(), case_file())
        self.assertEqual(result["error"]["code"], "PLANNER_POLICY_ERROR")

    def test_external_action_policy_is_rejected(self):
        policy = load("policies/planner_policy_v0_1.json")
        policy["external_actions_allowed"] = True
        result = PromptyPlanner(policy=policy).plan(mission(), case_file())
        self.assertEqual(result["error"]["code"], "PLANNER_POLICY_ERROR")

    def test_source_documents_are_not_mutated(self):
        original_mission = mission()
        original_case = case_file()
        left, right = copy.deepcopy(original_mission), copy.deepcopy(original_case)
        PromptyPlanner().plan(left, right)
        self.assertEqual(left, original_mission)
        self.assertEqual(right, original_case)


if __name__ == "__main__":
    unittest.main()
