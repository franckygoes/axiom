import copy
import unittest

from axiom_missions import MissionRegistryError, get_profile, load_registry, validate_registry


class MissionRegistryTests(unittest.TestCase):
    def test_registry_has_closed_v02_profile_set(self):
        registry = validate_registry(load_registry())
        self.assertEqual(
            {item["domain"] for item in registry["profiles"]},
            {"CRISIS_ANALYSIS", "CYBER", "OSINT", "TRADING_ANALYTICS", "FRAUD", "AVASO_BILLING"},
        )

    def test_every_profile_has_four_required_proof_scenarios(self):
        for profile in validate_registry(load_registry())["profiles"]:
            self.assertEqual(profile["required_scenarios"], [
                "NOMINAL", "AMBIGUOUS", "CONTRADICTION", "TAMPER"
            ])

    def test_every_profile_is_local_and_read_only(self):
        registry = validate_registry(load_registry())
        self.assertFalse(registry["external_actions_allowed"])
        self.assertTrue(all(item["allowed_actions"] == ["ANALYZE_LOCAL_EVIDENCE"] for item in registry["profiles"]))

    def test_trading_profile_forbids_orders_and_advice(self):
        profile = get_profile("HISTORICAL_MARKET_ANALYSIS_V0_1")
        self.assertIn("PLACE_ORDER", profile["forbidden_actions"])
        self.assertIn("PERSONALIZED_FINANCIAL_ADVICE", profile["forbidden_actions"])

    def test_osint_profile_forbids_live_collection(self):
        profile = get_profile("OSINT_CORPUS_AUDIT_V0_1")
        self.assertIn("COLLECT_LIVE_DATA", profile["forbidden_actions"])

    def test_avaso_profile_is_registered_and_forbids_external_billing_actions(self):
        profile = get_profile("AVASO_BILLING_V0_1")
        self.assertEqual(profile["domain"], "AVASO_BILLING")
        self.assertIn("CREATE_INVOICE", profile["forbidden_actions"])
        self.assertIn("SEND_MAIL", profile["forbidden_actions"])
        self.assertIn("CALL_EXTERNAL_TOOL", profile["forbidden_actions"])

    def test_dynamic_profile_creation_is_rejected(self):
        registry = load_registry()
        registry["dynamic_profiles_allowed"] = True
        with self.assertRaises(MissionRegistryError):
            validate_registry(registry)

    def test_missing_scenario_is_rejected(self):
        registry = load_registry()
        registry["profiles"][0]["required_scenarios"].pop()
        with self.assertRaises(MissionRegistryError):
            validate_registry(registry)

    def test_source_is_not_mutated(self):
        registry = load_registry()
        expected = copy.deepcopy(registry)
        validate_registry(registry)
        self.assertEqual(registry, expected)


if __name__ == "__main__":
    unittest.main()
