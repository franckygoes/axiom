from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import demo


class DemoScenarioTests(unittest.TestCase):
    def test_generic_allow(self) -> None:
        self.assertEqual(demo.run_scenario("generic-allow"), demo.EXPECTED["generic-allow"])

    def test_generic_review(self) -> None:
        self.assertEqual(demo.run_scenario("generic-review"), demo.EXPECTED["generic-review"])

    def test_generic_block(self) -> None:
        self.assertEqual(demo.run_scenario("generic-block"), demo.EXPECTED["generic-block"])

    def test_chain_review_stays_not_publishable(self) -> None:
        self.assertEqual(demo.run_scenario("chain-review"), demo.EXPECTED["chain-review"])

    def test_missing_governance_fails_closed(self) -> None:
        self.assertEqual(
            demo.run_scenario("chain-contract-error"),
            demo.EXPECTED["chain-contract-error"],
        )

    def test_all_scenarios(self) -> None:
        self.assertEqual(len(demo.check_all()), 5)

    def test_cli_check_works_outside_release_directory(self) -> None:
        with tempfile.TemporaryDirectory() as cwd:
            result = subprocess.run(
                [sys.executable, str(Path(demo.__file__).resolve()), "--check"],
                cwd=cwd,
                check=False,
                capture_output=True,
                text=True,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("AXIOM_DEMO_CHECK=PASS scenarios=5", result.stdout)
