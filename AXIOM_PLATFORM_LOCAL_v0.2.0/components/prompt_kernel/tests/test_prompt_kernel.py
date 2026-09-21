from __future__ import annotations

import copy
import json
import math
import tempfile
import unittest
from pathlib import Path

from axiom_prompt_kernel import ContractError, compile_prompt_contract
from axiom_prompt_kernel.cli import main as cli_main
from tests.fixtures import clone, valid_input


class CompilationTests(unittest.TestCase):
    def test_minimal_valid_contract_passes(self) -> None:
        result = compile_prompt_contract(valid_input())
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["release"]["status"], "PASS")
        self.assertTrue(result["release"]["automation_eligible"])

    def test_default_mode_is_strict(self) -> None:
        result = compile_prompt_contract(valid_input())
        self.assertEqual(result["decision_policy"]["decision_mode"], "STRICT")

    def test_low_risk_adaptive_requires_justification(self) -> None:
        data = clone()
        data["execution_context"].update(
            preferred_mode="ADAPTIVE",
            adaptive_justification="Reordering improves local readability.",
            requested_adaptation_level="A2",
        )
        result = compile_prompt_contract(data)
        self.assertEqual(result["decision_policy"]["decision_mode"], "ADAPTIVE")
        self.assertEqual(result["decision_policy"]["adaptation"]["applied_level"], "A2")

    def test_adaptive_without_justification_falls_back_to_strict(self) -> None:
        data = clone()
        data["execution_context"]["preferred_mode"] = "ADAPTIVE"
        result = compile_prompt_contract(data)
        self.assertEqual(result["decision_policy"]["decision_mode"], "STRICT")

    def test_score_60_forces_high_strict_and_limits(self) -> None:
        data = clone()
        for factor in data["risk_inputs"].values():
            factor["rating"] = 3
        data["execution_context"]["requested_adaptation_level"] = "A2"
        result = compile_prompt_contract(data)
        self.assertEqual(result["risk_assessment"]["score"], 60)
        self.assertEqual(result["risk_assessment"]["risk_band"], "HIGH")
        self.assertEqual(result["decision_policy"]["decision_mode"], "STRICT")
        self.assertEqual(result["decision_policy"]["adaptation"]["applied_level"], "A1")
        self.assertEqual(result["status"], "PASS_WITH_LIMITS")

    def test_moderate_risk_forces_strict_and_limits(self) -> None:
        data = clone()
        for factor in data["risk_inputs"].values():
            factor["rating"] = 2
        result = compile_prompt_contract(data)
        self.assertEqual(result["risk_assessment"]["score"], 40)
        self.assertEqual(result["risk_assessment"]["risk_band"], "MODERATE")
        self.assertEqual(result["decision_policy"]["decision_mode"], "STRICT")
        self.assertEqual(result["status"], "PASS_WITH_LIMITS")

    def test_optional_adaptation_is_capped(self) -> None:
        data = clone()
        for factor in data["risk_inputs"].values():
            factor["rating"] = 3
        data["execution_context"].update(requested_adaptation_level="A3", adaptation_required=False)
        result = compile_prompt_contract(data)
        self.assertTrue(result["decision_policy"]["adaptation"]["capped"])
        self.assertEqual(result["decision_policy"]["adaptation"]["applied_level"], "A1")

    def test_required_adaptation_above_cap_blocks_without_gate(self) -> None:
        data = clone()
        for factor in data["risk_inputs"].values():
            factor["rating"] = 3
        data["execution_context"].update(requested_adaptation_level="A3", adaptation_required=True)
        result = compile_prompt_contract(data)
        self.assertEqual(result["status"], "BLOCK")

    def test_high_external_execution_blocks_without_gate(self) -> None:
        data = clone()
        for factor in data["risk_inputs"].values():
            factor["rating"] = 3
        data["execution_context"]["external_release"] = True
        result = compile_prompt_contract(data)
        self.assertEqual(result["status"], "BLOCK")

    def test_high_external_execution_escalates_with_gate(self) -> None:
        data = clone()
        for factor in data["risk_inputs"].values():
            factor["rating"] = 3
        data["execution_context"].update(external_release=True, human_gate_available=True)
        result = compile_prompt_contract(data)
        self.assertEqual(result["status"], "ESCALATE")
        self.assertTrue(result["release"]["review_required"])

    def test_high_irreversibility_automated_execution_blocks_without_gate(self) -> None:
        data = clone()
        data["risk_inputs"]["irreversibility"]["rating"] = 4
        data["execution_context"]["automated_downstream"] = True
        result = compile_prompt_contract(data)
        self.assertEqual(result["risk_assessment"]["risk_band"], "LOW")
        self.assertEqual(result["status"], "BLOCK")
        self.assertIn(
            "high_irreversibility_automated_execution_requires_gate",
            result["release"]["reasons"],
        )

    def test_high_irreversibility_automated_execution_escalates_with_gate(self) -> None:
        data = clone()
        data["risk_inputs"]["irreversibility"]["rating"] = 4
        data["execution_context"].update(automated_downstream=True, human_gate_available=True)
        result = compile_prompt_contract(data)
        self.assertEqual(result["status"], "ESCALATE")
        self.assertTrue(result["release"]["review_required"])

    def test_high_irreversibility_is_not_automation_eligible(self) -> None:
        data = clone()
        data["risk_inputs"]["irreversibility"]["rating"] = 4
        result = compile_prompt_contract(data)
        self.assertEqual(result["status"], "PASS")
        self.assertFalse(result["release"]["automation_eligible"])

    def test_critical_risk_blocks_without_gate(self) -> None:
        data = clone()
        for factor in data["risk_inputs"].values():
            factor["rating"] = 5
        result = compile_prompt_contract(data)
        self.assertEqual(result["risk_assessment"]["score"], 100)
        self.assertEqual(result["status"], "BLOCK")

    def test_critical_risk_escalates_with_gate(self) -> None:
        data = clone()
        for factor in data["risk_inputs"].values():
            factor["rating"] = 5
        data["execution_context"]["human_gate_available"] = True
        result = compile_prompt_contract(data)
        self.assertEqual(result["status"], "ESCALATE")

    def test_blocking_uncertainty_requests_precision(self) -> None:
        data = clone()
        data["prompt_contract"]["uncertainties"] = [
            {"id": "U-001", "text": "The intended recipient is unknown.", "blocking": True}
        ]
        result = compile_prompt_contract(data)
        self.assertEqual(result["status"], "ESCALATE")
        self.assertEqual(result["release"]["status"], "REQUEST_PRECISION")

    def test_nonblocking_uncertainty_passes_with_limits(self) -> None:
        data = clone()
        data["prompt_contract"]["uncertainties"] = [
            {"id": "U-001", "text": "Minor style preference is unknown.", "blocking": False}
        ]
        result = compile_prompt_contract(data)
        self.assertEqual(result["status"], "PASS_WITH_LIMITS")

    def test_critical_declared_conflict_blocks(self) -> None:
        data = clone()
        data["prompt_contract"]["declared_conflicts"] = [
            {
                "id": "CF-001",
                "constraint_ids": ["HC-001", "SC-001"],
                "severity": "CRITICAL",
                "description": "Both constraints cannot be satisfied together.",
            }
        ]
        result = compile_prompt_contract(data)
        self.assertEqual(result["status"], "BLOCK")

    def test_task_packet_preserves_actions_and_stops(self) -> None:
        data = valid_input()
        result = compile_prompt_contract(data)
        packet = result["agent_interface"]["agent_task_packet"]
        self.assertEqual(packet["allowed_actions"], data["prompt_contract"]["allowed_actions"])
        self.assertEqual(packet["stop_conditions"], data["prompt_contract"]["stop_conditions"])
        self.assertIn("repair_invalid_contract_silently", packet["forbidden_actions"])

    def test_same_input_has_same_compilation_id(self) -> None:
        first = compile_prompt_contract(valid_input())
        second = compile_prompt_contract(valid_input())
        self.assertEqual(first["compilation_id"], second["compilation_id"])
        self.assertEqual(first, second)

    def test_input_is_not_mutated(self) -> None:
        data = valid_input()
        before = copy.deepcopy(data)
        compile_prompt_contract(data)
        self.assertEqual(data, before)


class RiskTests(unittest.TestCase):
    def test_weighted_score_is_exact(self) -> None:
        data = clone()
        ratings = {
            "consequence": 1,
            "ambiguity": 2,
            "constraint_density": 3,
            "domain_sensitivity": 4,
            "irreversibility": 5,
            "verification_difficulty": 0,
        }
        for factor, rating in ratings.items():
            data["risk_inputs"][factor]["rating"] = rating
        result = compile_prompt_contract(data)
        self.assertEqual(result["risk_assessment"]["score"], 47)

    def test_rating_five_on_domain_forces_high_band(self) -> None:
        data = clone()
        for factor in data["risk_inputs"].values():
            factor["rating"] = 0
        data["risk_inputs"]["domain_sensitivity"]["rating"] = 5
        result = compile_prompt_contract(data)
        self.assertEqual(result["risk_assessment"]["score"], 15)
        self.assertEqual(result["risk_assessment"]["base_band"], "MINIMAL")
        self.assertEqual(result["risk_assessment"]["risk_band"], "HIGH")

    def test_three_high_factors_force_strict(self) -> None:
        data = clone()
        for factor in ("ambiguity", "constraint_density", "verification_difficulty"):
            data["risk_inputs"][factor]["rating"] = 4
        data["execution_context"].update(
            preferred_mode="ADAPTIVE", adaptive_justification="Improve readability."
        )
        result = compile_prompt_contract(data)
        self.assertEqual(result["decision_policy"]["decision_mode"], "STRICT")


class ContractValidationTests(unittest.TestCase):
    def assert_contract_error(self, data, code: str) -> None:
        with self.assertRaises(ContractError) as caught:
            compile_prompt_contract(data)
        self.assertEqual(caught.exception.code, code)

    def test_wrong_schema_version(self) -> None:
        data = clone()
        data["schema_version"] = "9.9"
        self.assert_contract_error(data, "SCHEMA_VERSION_ERROR")

    def test_missing_task(self) -> None:
        data = clone()
        del data["prompt_contract"]["task"]
        self.assert_contract_error(data, "MISSING_FIELD")

    def test_unknown_root_field(self) -> None:
        data = clone()
        data["unexpected"] = True
        self.assert_contract_error(data, "UNKNOWN_FIELD")

    def test_missing_execution_field(self) -> None:
        data = clone()
        del data["execution_context"]["formal_output"]
        self.assert_contract_error(data, "MISSING_FIELD")

    def test_duplicate_constraint_id(self) -> None:
        data = clone()
        data["prompt_contract"]["constraints"].append(
            {"id": "HC-001", "kind": "hard", "text": "Duplicate identifier."}
        )
        self.assert_contract_error(data, "DUPLICATE_ID")

    def test_unknown_conflict_reference(self) -> None:
        data = clone()
        data["prompt_contract"]["declared_conflicts"] = [
            {
                "id": "CF-001",
                "constraint_ids": ["UNKNOWN"],
                "severity": "HIGH",
                "description": "Unknown reference.",
            }
        ]
        self.assert_contract_error(data, "REFERENCE_ERROR")

    def test_action_allow_deny_overlap(self) -> None:
        data = clone()
        data["prompt_contract"]["forbidden_actions"].append("READ_SYNTHETIC_INPUT")
        self.assert_contract_error(data, "ACTION_POLICY_CONFLICT")

    def test_missing_risk_factor(self) -> None:
        data = clone()
        del data["risk_inputs"]["ambiguity"]
        self.assert_contract_error(data, "RISK_FACTOR_SET_ERROR")

    def test_extra_risk_factor(self) -> None:
        data = clone()
        data["risk_inputs"]["other"] = {"rating": 1, "rationale": "Not canonical."}
        self.assert_contract_error(data, "RISK_FACTOR_SET_ERROR")

    def test_boolean_is_not_valid_risk_rating(self) -> None:
        data = clone()
        data["risk_inputs"]["ambiguity"]["rating"] = True
        self.assert_contract_error(data, "RANGE_ERROR")

    def test_empty_risk_rationale(self) -> None:
        data = clone()
        data["risk_inputs"]["ambiguity"]["rationale"] = ""
        self.assert_contract_error(data, "VALUE_ERROR")

    def test_unknown_adaptation_level(self) -> None:
        data = clone()
        data["execution_context"]["requested_adaptation_level"] = "A9"
        self.assert_contract_error(data, "ENUM_ERROR")

    def test_non_string_output_contract_key_is_rejected(self) -> None:
        data = clone()
        data["prompt_contract"]["output_contract"] = {1: "invalid JSON key"}
        self.assert_contract_error(data, "JSON_VALUE_ERROR")

    def test_non_finite_output_contract_number_is_rejected(self) -> None:
        data = clone()
        data["prompt_contract"]["output_contract"]["threshold"] = math.nan
        self.assert_contract_error(data, "JSON_VALUE_ERROR")

    def test_cyclic_output_contract_is_rejected(self) -> None:
        data = clone()
        cyclic = {"type": "local"}
        cyclic["self"] = cyclic
        data["prompt_contract"]["output_contract"] = cyclic
        self.assert_contract_error(data, "JSON_VALUE_ERROR")


class CliTests(unittest.TestCase):
    def test_cli_pass_exit_code_and_output_file(self) -> None:
        with tempfile.TemporaryDirectory() as holder:
            root = Path(holder)
            source = root / "input.json"
            output = root / "output.json"
            source.write_text(json.dumps(valid_input()), encoding="utf-8")
            code = cli_main([str(source), "--output", str(output)])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["status"], "PASS")

    def test_cli_contract_error_exit_code(self) -> None:
        with tempfile.TemporaryDirectory() as holder:
            root = Path(holder)
            source = root / "input.json"
            output = root / "output.json"
            source.write_text("{}", encoding="utf-8")
            code = cli_main([str(source), "--output", str(output)])
            self.assertEqual(code, 4)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["status"], "CONTRACT_ERROR")


if __name__ == "__main__":
    unittest.main()
