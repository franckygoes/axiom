from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from axiom_platform import (
    resume_persistent_mission,
    run_persistence_resilience_proof_suite,
    start_persistent_mission,
)


ROOT = Path(__file__).resolve().parents[1]
PROOF_ROOT = ROOT / "examples" / "persistence_recovery" / "proofs_v0_2"
KEY = b"axiom-persistence-platform-test-key-0001"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def mission():
    return load_json(
        ROOT / "components" / "prompty_planner" / "examples" / "mission_fictional_crisis.json"
    )


def case_file():
    return load_json(
        ROOT / "components" / "ruche" / "examples" / "fictional_crisis_case.json"
    )


class PersistenceResilienceV02Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = run_persistence_resilience_proof_suite()

    def directory(self) -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        return Path(holder.name) / "run"

    def test_suite_passes_ten_scenarios(self):
        self.assertEqual(self.result["status"], "PASS")
        self.assertEqual(self.result["scenario_count"], 10)
        self.assertTrue(all(proof["status"] == "PASS" for proof in self.result["proofs"]))

    def test_suite_covers_exact_resilience_contract(self):
        self.assertEqual(
            {proof["scenario"] for proof in self.result["proofs"]},
            {
                "CONTROLLED_RESUME_PLAN_READY",
                "CONTROLLED_RESUME_HIVE_COMPLETED",
                "ABRUPT_RECOVERY_PLAN_READY",
                "ABRUPT_RECOVERY_HIVE_COMPLETED",
                "WRONG_KEY",
                "ARTIFACT_TAMPER",
                "UNEXPECTED_FILE",
                "VERSION_DRIFT",
                "RECOVERY_BINDING",
                "RECOVERY_CONFIRMATION",
            },
        )

    def test_controlled_resumes_cross_process_without_reexecution(self):
        controlled = [
            proof for proof in self.result["proofs"]
            if proof["scenario"].startswith("CONTROLLED_RESUME_")
        ]
        for proof in controlled:
            self.assertTrue(proof["checks"]["separate_process"])
            self.assertTrue(proof["checks"]["no_reexecution"])
            self.assertEqual(proof["observed"]["plan_event_count"], 1)
            self.assertEqual(proof["observed"]["hive_event_count"], 1)

    def test_abrupt_exits_recover_from_exact_durable_checkpoint(self):
        abrupt = [
            proof for proof in self.result["proofs"]
            if proof["scenario"].startswith("ABRUPT_RECOVERY_")
        ]
        for proof in abrupt:
            self.assertTrue(proof["checks"]["abrupt_exit"])
            self.assertTrue(proof["checks"]["durable_active_checkpoint"])
            self.assertTrue(proof["checks"]["recovery_audited"])
            self.assertTrue(proof["checks"]["no_reexecution"])

    def test_invalid_resume_and_recovery_states_fail_closed(self):
        observed = {
            proof["scenario"]: proof["observed"]["error_code"]
            for proof in self.result["proofs"]
            if "error_code" in proof["observed"]
        }
        self.assertEqual(observed["WRONG_KEY"], "STATE_AUTH_ERROR")
        self.assertEqual(observed["ARTIFACT_TAMPER"], "MANIFEST_COVERAGE_ERROR")
        self.assertEqual(observed["UNEXPECTED_FILE"], "JOURNAL_STRUCTURE_ERROR")
        self.assertEqual(observed["VERSION_DRIFT"], "VERSION_DRIFT")
        self.assertEqual(observed["RECOVERY_BINDING"], "RECOVERY_BINDING_ERROR")
        self.assertEqual(observed["RECOVERY_CONFIRMATION"], "RECOVERY_CONFIRMATION_ERROR")

    def test_proof_suite_is_deterministic(self):
        self.assertEqual(self.result, run_persistence_resilience_proof_suite())

    def test_checked_in_proof_bundle_matches_runtime(self):
        self.assertEqual(load_json(PROOF_ROOT / "proof_suite.json"), self.result)

    def test_checked_in_proof_manifest_is_exact(self):
        proof = PROOF_ROOT / "proof_suite.json"
        expected = hashlib.sha256(proof.read_bytes()).hexdigest()
        self.assertEqual(
            (PROOF_ROOT / "MANIFEST_SHA256.txt").read_text(encoding="utf-8"),
            "%s  ./proof_suite.json\n" % expected,
        )
        self.assertEqual(
            {path.name for path in PROOF_ROOT.iterdir() if path.is_file()},
            {"MANIFEST_SHA256.txt", "proof_suite.json"},
        )

    def test_uninterrupted_run_does_not_claim_to_be_resumed(self):
        result = start_persistent_mission(mission(), case_file(), self.directory(), KEY)
        integrity = result["result"]["integrity"]
        self.assertFalse(integrity["resumed_without_agent_reexecution"])
        self.assertEqual(integrity["replay_verification"]["resume_event_count"], 0)
        self.assertTrue(integrity["replay_verification"]["no_completed_stage_reexecution"])

    def test_resume_proof_binds_artifact_digests_and_single_execution_counts(self):
        directory = self.directory()
        start_persistent_mission(
            mission(), case_file(), directory, KEY, stop_after="HIVE_COMPLETED"
        )
        result = resume_persistent_mission(directory, KEY)
        replay = result["result"]["integrity"]["replay_verification"]
        self.assertEqual(replay["plan_event_count"], 1)
        self.assertEqual(replay["hive_event_count"], 1)
        self.assertEqual(replay["resume_event_count"], 1)
        self.assertTrue(replay["planner_artifact_digest"].startswith("sha256:"))
        self.assertTrue(replay["hive_artifact_digest"].startswith("sha256:"))


if __name__ == "__main__":
    unittest.main()
