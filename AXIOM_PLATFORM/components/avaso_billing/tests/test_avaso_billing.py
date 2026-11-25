from __future__ import annotations

import unittest

from axiom_avaso_billing import (
    MODEL_ID,
    build_hive,
    build_planner,
    build_registry,
    normalize_natural_language,
)


class NaturalLanguageIntakeTests(unittest.TestCase):
    def test_french_request_becomes_dedicated_contract(self):
        result = normalize_natural_language("Prépare la facturation AVASO de novembre 2026.")
        self.assertEqual(result["status"], "READY")
        self.assertEqual(result["mission"]["mission_profile"], MODEL_ID)
        self.assertEqual(result["case_file"]["signals"][1]["claim_value"], "2026-11")
        self.assertTrue(result["normalization_digest"].startswith("sha256:"))

    def test_missing_period_returns_needs_input_without_contract(self):
        result = normalize_natural_language("Prépare la facturation AVASO.")
        self.assertEqual(result["status"], "NEEDS_INPUT")
        self.assertIsNone(result["mission"])
        self.assertTrue(any("période" in question for question in result["questions"]))

    def test_another_domain_is_not_silently_routed(self):
        result = normalize_natural_language("Analyse le marché historique de novembre 2026.")
        self.assertEqual(result["status"], "NEEDS_INPUT")
        self.assertIsNone(result["mission"])


class DedicatedRuntimeTests(unittest.TestCase):
    def inputs(self):
        result = normalize_natural_language("Prépare la facturation AVASO de novembre 2026.")
        return result["mission"], result["case_file"]

    def fet_signal(self, evidence_status="CORROBORATED", pricing_status="VERIFIED"):
        return {
            "signal_id": "SIG-FET-001",
            "statement": "FET-001 corroborée par la source locale autorisée.",
            "source_id": "LOCAL-FET-EVIDENCE-001",
            "evidence_status": evidence_status,
            "claim_key": "fet_record:FET-001",
            "claim_value": {
                "fet_id": "FET-001",
                "billing_period": "2026-11",
                "service_date": "2026-11-12",
                "amount_eur": 230.0,
                "rate_eur": 230.0,
                "rate_source_id": "AVASO-CONTRACT-RATE-001",
                "pricing_status": pricing_status,
            },
        }

    def test_registry_contains_only_dedicated_avaso_agents(self):
        self.assertEqual(build_registry().agent_ids(), (
            "AVASO_BILLING_CONTROLLER",
            "AVASO_BILLING_REPORTER",
            "AVASO_FET_RECONCILER",
            "AVASO_REQUEST_ANALYST",
        ))

    def test_planner_binds_only_dedicated_topology(self):
        mission, case_file = self.inputs()
        result = build_planner().plan(mission, case_file)
        self.assertEqual(result["status"], "READY")
        self.assertEqual(result["hive_plan"]["mission_profile"], MODEL_ID)
        self.assertEqual(result["hive_plan"]["topology"]["agent_sequence"], [
            "AVASO_REQUEST_ANALYST",
            "AVASO_FET_RECONCILER",
            "AVASO_BILLING_CONTROLLER",
            "AVASO_BILLING_REPORTER",
        ])

    def test_hive_returns_review_when_fet_evidence_is_missing(self):
        mission, case_file = self.inputs()
        plan = build_planner().plan(mission, case_file)["hive_plan"]
        result = build_hive().run(case_file, hive_plan=plan)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["mission_profile"], MODEL_ID)
        self.assertEqual(result["final_briefing"]["decision"], "REVIEW")
        self.assertIn("FET_EVIDENCE_MISSING", result["final_briefing"]["needs_input"])
        self.assertEqual([item["agent_id"] for item in result["agent_runs"]], [
            "AVASO_REQUEST_ANALYST",
            "AVASO_FET_RECONCILER",
            "AVASO_BILLING_CONTROLLER",
            "AVASO_BILLING_REPORTER",
        ])

    def test_unverified_fet_cannot_produce_pass(self):
        mission, case_file = self.inputs()
        case_file["signals"].append(self.fet_signal(evidence_status="UNVERIFIED"))
        plan = build_planner().plan(mission, case_file)["hive_plan"]
        result = build_hive().run(case_file, hive_plan=plan)
        self.assertEqual(result["final_briefing"]["decision"], "REVIEW")
        self.assertIn("FET_EVIDENCE_INVALID", result["final_briefing"]["needs_input"])
        self.assertFalse(result["final_briefing"]["evidence_validation"]["all_evidence_corroborated"])

    def test_unverified_pricing_cannot_produce_pass(self):
        mission, case_file = self.inputs()
        case_file["signals"].append(self.fet_signal(pricing_status="UNVERIFIED"))
        plan = build_planner().plan(mission, case_file)["hive_plan"]
        result = build_hive().run(case_file, hive_plan=plan)
        self.assertEqual(result["final_briefing"]["decision"], "REVIEW")
        self.assertIn("FET_EVIDENCE_INVALID", result["final_briefing"]["needs_input"])

    def test_fully_bound_fet_and_pricing_can_pass(self):
        mission, case_file = self.inputs()
        case_file["signals"].append(self.fet_signal())
        plan = build_planner().plan(mission, case_file)["hive_plan"]
        result = build_hive().run(case_file, hive_plan=plan)
        validation = result["final_briefing"]["evidence_validation"]
        self.assertEqual(result["final_briefing"]["decision"], "PASS")
        self.assertEqual(validation["validated_fet_count"], 1)
        self.assertTrue(validation["all_evidence_corroborated"])
        self.assertTrue(validation["all_pricing_verified"])
        self.assertTrue(validation["all_periods_match"])


if __name__ == "__main__":
    unittest.main()
