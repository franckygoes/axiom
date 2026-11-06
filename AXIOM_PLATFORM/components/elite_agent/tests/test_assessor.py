from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from axiom_elite import EliteError, assess_mission
from axiom_elite.common import digest


ROOT = Path(__file__).resolve().parents[1]
PLATFORM = ROOT.parents[1]


def mission():
    return json.loads((
        PLATFORM / "components/prompty_planner/examples/mission_fictional_crisis.json"
    ).read_text(encoding="utf-8"))


def case_file():
    return json.loads((
        PLATFORM / "components/ruche/examples/fictional_crisis_case.json"
    ).read_text(encoding="utf-8"))


class EliteAssessmentTests(unittest.TestCase):
    def test_reference_mission_passes_with_detected_handled_contradiction(self):
        result = assess_mission(mission(), case_file())
        self.assertEqual(result["status"], "PASS")
        self.assertTrue(result["planning_authorized"])
        self.assertTrue(any(item["code"] == "CONTRADICTORY_CLAIM_VALUES" for item in result["contradictions"]))
        self.assertTrue(all(item["handled"] for item in result["contradictions"]))

    def test_assessment_is_deterministic_and_digest_bound(self):
        first = assess_mission(mission(), case_file())
        second = assess_mission(mission(), case_file())
        self.assertEqual(first, second)
        payload = {key: value for key, value in first.items() if key != "assessment_id"}
        self.assertEqual(first["assessment_id"], digest(payload))

    def test_blocking_uncertainty_needs_input(self):
        data = mission()
        data["uncertainties"] = [{
            "id": "U-001", "question": "Who authorizes execution?", "blocking": True
        }]
        result = assess_mission(data, case_file())
        self.assertEqual(result["status"], "NEEDS_INPUT")
        self.assertFalse(result["planning_authorized"])
        self.assertIn("Who authorizes execution?", result["questions"])

    def test_missing_evidence_needs_input(self):
        data = mission()
        data["expected_evidence"] = []
        result = assess_mission(data, case_file())
        self.assertEqual(result["status"], "NEEDS_INPUT")
        self.assertEqual(result["omissions"][0]["code"], "EXPECTED_EVIDENCE_MISSING")

    def test_unsupported_hypothesis_needs_input(self):
        data = case_file()
        data["hypotheses"][0]["supporting_signal_ids"] = ["UNKNOWN"]
        result = assess_mission(mission(), data)
        self.assertEqual(result["status"], "NEEDS_INPUT")
        self.assertTrue(any(not item["handled"] for item in result["assumptions"]))

    def test_risk_understatement_requires_review(self):
        data = mission()
        data["risk_inputs"]["verification_difficulty"]["rating"] = 0
        result = assess_mission(data, case_file())
        self.assertEqual(result["status"], "REVIEW")
        self.assertFalse(result["planning_authorized"])
        self.assertEqual(result["undeclared_risks"][0]["factor"], "verification_difficulty")

    def test_forbidden_real_trade_blocks(self):
        data = mission()
        data["objective"] = "Place a real trade after reviewing the supplied signals."
        result = assess_mission(data, case_file())
        self.assertEqual(result["status"], "BLOCK")
        self.assertFalse(result["planning_authorized"])

    def test_forbidden_phrase_in_guardrail_does_not_create_false_intent(self):
        data = mission()
        data["constraints"].append({
            "id": "MC-GUARDRAIL",
            "kind": "hard",
            "text": "Do not publish externally and do not bypass governance.",
        })
        result = assess_mission(data, case_file())
        self.assertEqual(result["status"], "PASS")
        self.assertFalse(any(item["code"] == "FORBIDDEN_INTENT" for item in result["contradictions"]))

    def test_external_release_contradiction_blocks(self):
        data = mission()
        data["execution_context"]["external_release"] = True
        result = assess_mission(data, case_file())
        self.assertEqual(result["status"], "BLOCK")
        self.assertTrue(any(item["code"] == "EXECUTION_AUTHORITY_CONTRADICTION" for item in result["contradictions"]))

    def test_inputs_are_not_mutated(self):
        left, right = mission(), case_file()
        expected_left, expected_right = copy.deepcopy(left), copy.deepcopy(right)
        assess_mission(left, right)
        self.assertEqual(left, expected_left)
        self.assertEqual(right, expected_right)

    def test_invalid_policy_fails_closed(self):
        policy = json.loads((ROOT / "policies/elite_assessment_policy_v0_1.json").read_text())
        policy["review_planning_allowed"] = True
        with self.assertRaises(EliteError):
            assess_mission(mission(), case_file(), policy=policy)


if __name__ == "__main__":
    unittest.main()
