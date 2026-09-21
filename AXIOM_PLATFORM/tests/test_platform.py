from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from axiom_platform import (
    derive_governance_category,
    execute_legacy_chain,
    run_governed_hive,
    run_planned_governed_hive,
)


ROOT = Path(__file__).resolve().parents[1]


def case_file():
    return json.loads(
        (ROOT / "components" / "ruche" / "examples" / "fictional_crisis_case.json").read_text(encoding="utf-8")
    )


def mission():
    return json.loads(
        (ROOT / "components" / "prompty_planner" / "examples" / "mission_fictional_crisis.json").read_text(encoding="utf-8")
    )


class HistoricalCompatibilityTests(unittest.TestCase):
    def test_historical_five_stage_chain_remains_executable(self):
        result = execute_legacy_chain()
        self.assertEqual(result["runtime_status"], "SUCCESS")
        self.assertEqual(result["decision"]["component"], "DECISION_ENGINE_BLUEPRINT")

    def test_historical_content_and_governance_vocabularies_stay_distinct(self):
        payload = execute_legacy_chain()["decision"]["payload"]
        self.assertEqual(payload["content_decision"], "ACCEPT")
        self.assertEqual(payload["governance_decision"], "REVIEW")
        self.assertFalse(payload["publish_ready"])


class GovernedHiveTests(unittest.TestCase):
    def test_fictional_review_is_not_downgraded(self):
        result = run_governed_hive(case_file())
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["hive"]["final_briefing"]["decision"], "REVIEW")
        self.assertEqual(result["governance"]["decision"], "REVIEW")

    def test_clean_case_can_be_allowed(self):
        data = case_file()
        data["signals"] = data["signals"][:2]
        data["hypotheses"] = data["hypotheses"][:1]
        result = run_governed_hive(data, run_id="RUN-CLEAN-001")
        self.assertEqual(result["hive"]["final_briefing"]["decision"], "PASS")
        self.assertEqual(result["governance"]["decision"], "ALLOW")

    def test_no_corroborated_fact_is_blocked(self):
        data = case_file()
        for signal in data["signals"]:
            signal["evidence_status"] = "SINGLE_SOURCE"
        result = run_governed_hive(data, run_id="RUN-BLOCK-001")
        self.assertEqual(result["hive"]["final_briefing"]["decision"], "BLOCK")
        self.assertEqual(result["governance"]["decision"], "BLOCK")

    def test_safe_stop_maps_to_block(self):
        data = case_file()
        data["signals"][0]["evidence_status"] = "CERTAIN_BY_ASSERTION"
        result = run_governed_hive(data, run_id="RUN-INVALID-001")
        self.assertEqual(result["hive"]["status"], "SAFE_STOP")
        self.assertEqual(result["governance"]["decision"], "BLOCK")

    def test_adapter_is_fail_closed(self):
        self.assertEqual(derive_governance_category({"status": "UNKNOWN"}), "BLOCK")
        self.assertEqual(derive_governance_category({"status": "INTERRUPTED"}), "REVIEW")

    def test_fixed_execution_is_deterministic(self):
        first = run_governed_hive(copy.deepcopy(case_file()))
        second = run_governed_hive(copy.deepcopy(case_file()))
        self.assertEqual(first, second)

    def test_integrity_chain_survives_platform_boundary(self):
        result = run_governed_hive(case_file())
        self.assertTrue(result["integrity"]["message_chain_verified"])
        self.assertTrue(result["integrity"]["hive_result_digest"].startswith("sha256:"))
        self.assertTrue(result["integrity"]["governance_result_digest"].startswith("sha256:"))


class PlannedGovernedHiveTests(unittest.TestCase):
    def test_complete_planned_path_passes(self):
        result = run_planned_governed_hive(mission(), case_file())
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["prompty_planner"]["status"], "READY")
        self.assertEqual(result["hive"]["status"], "COMPLETED")
        self.assertEqual(result["governance"]["decision"], "REVIEW")

    def test_exact_plan_is_bound_at_ruche_boundary(self):
        result = run_planned_governed_hive(mission(), case_file())
        self.assertTrue(result["integrity"]["hive_plan_bound"])
        self.assertEqual(
            result["hive"]["hive_plan_id"],
            result["prompty_planner"]["hive_plan"]["plan_id"],
        )

    def test_needs_input_stops_before_ruche(self):
        data = mission()
        data["uncertainties"] = [{"id": "U-1", "question": "Autoriser l'exécution locale?", "blocking": True}]
        result = run_planned_governed_hive(data, case_file())
        self.assertEqual(result["status"], "SAFE_STOP")
        self.assertEqual(result["stopped_at"], "PROMPTY_PLANNER")
        self.assertIsNone(result["hive"])
        self.assertIsNone(result["governance"])

    def test_invalid_contract_stops_before_ruche(self):
        data = mission()
        data["mission_profile"] = "UNKNOWN"
        result = run_planned_governed_hive(data, case_file())
        self.assertEqual(result["prompty_planner"]["status"], "CONTRACT_ERROR")
        self.assertFalse(result["integrity"]["hive_plan_bound"])

    def test_fixed_planned_path_is_deterministic(self):
        first = run_planned_governed_hive(mission(), case_file())
        second = run_planned_governed_hive(mission(), case_file())
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
