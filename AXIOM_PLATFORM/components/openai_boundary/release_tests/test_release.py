from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ReleaseTests(unittest.TestCase):
    def test_version_and_policy_match(self):
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        policy = json.loads((ROOT / "policies" / "openai_boundary_v0_1.json").read_text(encoding="utf-8"))
        self.assertEqual(version, "0.1.0")
        self.assertEqual(policy["component_version"], version)

    def test_provider_execution_remains_closed(self):
        policy = json.loads((ROOT / "policies" / "openai_boundary_v0_1.json").read_text(encoding="utf-8"))
        self.assertFalse(policy["network_authorized"])
        self.assertFalse(policy["provider_execution_authorized"])
        self.assertFalse(policy["mcp_authorized"])
        self.assertFalse(policy["external_actions_authorized"])

    def test_current_models_are_explicit(self):
        policy = json.loads((ROOT / "policies" / "openai_boundary_v0_1.json").read_text(encoding="utf-8"))
        self.assertEqual(
            set(policy["allowed_models"]),
            {"gpt-6.2-astra", "gpt-6.2-sol", "gpt-6.1-terra", "gpt-6-luna"},
        )
        self.assertEqual(policy["surface_models"]["DECISIONS_API"], ["gpt-6-luna"])

    def test_contract_schema_is_closed(self):
        schema = json.loads((ROOT / "contracts" / "openai_observation.schema.json").read_text(encoding="utf-8"))
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(schema["properties"]["source"]["const"], "SYNTHETIC_TEST")


if __name__ == "__main__":
    unittest.main()
