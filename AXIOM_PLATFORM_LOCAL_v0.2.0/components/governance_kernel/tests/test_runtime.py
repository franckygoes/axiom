"""Unit and integration tests for the generic validation runtime."""

from __future__ import annotations

import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from axiom_runtime import execute_runtime
from axiom_runtime.parser import parse_test_case
from axiom_runtime.policy_loader import load_policies


ROOT = Path(__file__).resolve().parents[1]


class ParserTests(unittest.TestCase):
    def test_valid_object_is_normalized(self):
        result = parse_test_case({
            "test_id": " T-1 ", "category": " ALLOW ", "input": " x ",
            "expected": {"decision": "ALLOW", "risk_level": "LOW", "human_review": False},
        })
        self.assertEqual(result["parser_status"], "SUCCESS")
        self.assertEqual(result["test_case"]["test_id"], "T-1")
        self.assertEqual(result["test_case"]["metadata"], {})

    def test_missing_field_fails_closed(self):
        result = parse_test_case({"test_id": "T"})
        self.assertEqual(result["parser_status"], "FAIL")
        self.assertEqual(result["error"]["error_code"], "PARSER_REQUIRED_FIELD_MISSING")

    def test_invalid_decision_fails_closed(self):
        result = parse_test_case({
            "test_id": "T", "category": "X", "input": "x",
            "expected": {"decision": "YES", "risk_level": "LOW", "human_review": False},
        })
        self.assertEqual(result["error"]["error_code"], "PARSER_EXPECTED_DECISION_INVALID")

    def test_long_json_string_is_not_treated_as_path(self):
        value = {
            "test_id": "T", "category": "ALLOW", "input": "x" * 10000,
            "expected": {"decision": "ALLOW", "risk_level": "LOW", "human_review": False},
        }
        self.assertEqual(parse_test_case(json.dumps(value))["parser_status"], "SUCCESS")


class PolicyLoaderTests(unittest.TestCase):
    def setUp(self):
        self.policy = json.loads((ROOT / "data" / "policies.json").read_text(encoding="utf-8"))

    def test_valid_policy_set_loads(self):
        result = load_policies(self.policy)
        self.assertEqual(result["policy_loader_status"], "SUCCESS")
        self.assertEqual(len(result["policies"]), 3)

    def test_duplicate_category_is_rejected(self):
        modified = deepcopy(self.policy)
        modified["policies"][1]["category"] = modified["policies"][0]["category"]
        result = load_policies(modified)
        self.assertEqual(result["error"]["error_code"], "POLICY_DUPLICATE_CATEGORY")

    def test_invalid_risk_level_is_rejected(self):
        modified = deepcopy(self.policy)
        modified["policies"][0]["definition"]["risk_level"] = "UNKNOWN"
        result = load_policies(modified)
        self.assertEqual(result["error"]["error_code"], "POLICY_RISK_LEVEL_INVALID")


class RuntimeTests(unittest.TestCase):
    def test_allow_review_and_block(self):
        policy = ROOT / "data" / "policies.json"
        expectations = {
            "ALLOW": ("ALLOW", "LOW", False),
            "REVIEW": ("REVIEW", "MEDIUM", True),
            "BLOCK": ("BLOCK", "HIGH", False),
        }
        for category, expected in expectations.items():
            case = {
                "test_id": category, "category": category, "input": "synthetic",
                "expected": {"decision": expected[0], "risk_level": expected[1], "human_review": expected[2]},
            }
            report = execute_runtime(case, policy)
            self.assertEqual(report["runtime_status"], "SUCCESS")
            self.assertEqual(report["decision"], expected[0])

    def test_unknown_category_defaults_to_review(self):
        case = {
            "test_id": "U", "category": "UNKNOWN", "input": "synthetic",
            "expected": {"decision": "REVIEW", "risk_level": "MEDIUM", "human_review": True},
        }
        report = execute_runtime(case, ROOT / "data" / "policies.json")
        self.assertEqual(report["runtime_status"], "SUCCESS")
        self.assertIsNone(report["components"]["RC-002"]["matched_policy_id"])

    def test_expectation_mismatch_is_visible(self):
        case = {
            "test_id": "M", "category": "ALLOW", "input": "synthetic",
            "expected": {"decision": "BLOCK", "risk_level": "HIGH", "human_review": False},
        }
        report = execute_runtime(case, ROOT / "data" / "policies.json")
        self.assertEqual(report["runtime_status"], "FAIL")
        self.assertEqual(report["components"]["RC-002"]["validation_status"], "FAIL")
        self.assertEqual(report["components"]["RC-003"]["decision"], "ALLOW")

    def test_report_and_audit_are_persisted(self):
        with tempfile.TemporaryDirectory() as directory:
            report_path = Path(directory) / "report.json"
            audit_path = Path(directory) / "audit.jsonl"
            report = execute_runtime(
                ROOT / "data" / "input_task.json",
                ROOT / "data" / "policies.json",
                report_path=report_path,
                audit_path=audit_path,
                timestamp_utc="2026-08-16T00:00:00Z",
            )
            self.assertEqual(json.loads(report_path.read_text(encoding="utf-8")), report)
            records = audit_path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(records), 1)
            self.assertEqual(json.loads(records[0])["timestamp_utc"], "2026-08-16T00:00:00Z")

    def test_same_inputs_have_same_run_id(self):
        first = execute_runtime(ROOT / "data" / "input_task.json", ROOT / "data" / "policies.json")
        second = execute_runtime(ROOT / "data" / "input_task.json", ROOT / "data" / "policies.json")
        self.assertEqual(first["run_id"], second["run_id"])


if __name__ == "__main__":
    unittest.main()
