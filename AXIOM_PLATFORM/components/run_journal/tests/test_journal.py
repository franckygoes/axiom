from __future__ import annotations

import copy
import json
import hashlib
import tempfile
import unittest
from pathlib import Path

from axiom_run_journal import JournalError, RunJournal
from axiom_run_journal.common import digest


KEY = b"axiom-local-journal-test-key-0001"
VERSIONS = {"prompty_planner": "0.1.0", "ruche": "0.1.0", "governance_kernel": "1.0.0"}
MISSION = {"mission_id": "MISSION-PERSIST-001", "objective": "Local persistence test"}
CASE = {"case_id": "CASE-PERSIST-001", "signals": [], "hypotheses": []}


class JournalTests(unittest.TestCase):
    def journal(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name) / "run"
        journal = RunJournal.initialize(
            root, KEY, "RUN-PERSIST-001", "0.6.0-dev.1", VERSIONS,
            MISSION, CASE, "2026-11-06T17:00:00Z",
        )
        return root, journal

    def plan(self, journal, status="ACTIVE"):
        return journal.record(
            "PLAN_READY", status, "PLAN_READY", "planner_result.json",
            {"status": "READY", "hive_plan": {"plan_id": "sha256:" + "1" * 64}},
            "2026-11-06T17:01:00Z",
        )

    def intake_documents(self):
        mission = {**MISSION, "mission_profile": "AVASO_BILLING_V0_1"}
        request = {"schema_version": "0.1", "model_id": "AVASO_BILLING_V0_1", "text": "Facturation AVASO novembre 2026"}
        payload = {
            "schema_version": "0.1",
            "model_id": "AVASO_BILLING_V0_1",
            "status": "READY",
            "questions": [],
            "request_digest": digest({"text": request["text"], "model_id": request["model_id"]}),
            "mission": mission,
            "case_file": CASE,
        }
        result = {**payload, "normalization_digest": digest(payload)}
        return mission, request, result

    def intake_journal(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name) / "run"
        mission, request, result = self.intake_documents()
        journal = RunJournal.initialize(
            root, KEY, "RUN-PERSIST-INTAKE-001", "0.6.0-dev.1", VERSIONS,
            mission, CASE, "2026-11-06T17:00:00Z",
            intake_request=request, intake_result=result,
        )
        return root, journal, request, result

    def test_initial_journal_is_authenticated_and_bound(self):
        root, journal = self.journal()
        result = journal.verify("0.6.0-dev.1", VERSIONS)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["stage"], "MISSION_ACCEPTED")
        self.assertEqual(result["artifact_count"], 2)
        self.assertEqual(RunJournal.load(root, KEY).read_artifact("mission.json"), MISSION)

    def test_natural_language_intake_is_authenticated_and_bound(self):
        _, journal, request, result = self.intake_journal()
        verification = journal.verify("0.6.0-dev.1", VERSIONS)
        self.assertEqual(verification["artifact_count"], 4)
        self.assertEqual(journal.read_artifact("intake_request.json"), request)
        self.assertEqual(journal.read_artifact("intake_result.json"), result)
        self.assertIn("intake_request_digest", journal.state()["bindings"])

    def test_partial_intake_is_rejected_before_directory_creation(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name) / "run"
        with self.assertRaises(JournalError) as caught:
            RunJournal.initialize(
                root, KEY, "RUN-PERSIST-INTAKE-002", "0.6.0-dev.1", VERSIONS,
                MISSION, CASE, "2026-11-06T17:00:00Z",
                intake_request={"text": "AVASO"}, intake_result=None,
            )
        self.assertEqual(caught.exception.code, "INTAKE_BINDING_ERROR")
        self.assertFalse(root.exists())

    def test_mismatched_intake_mission_is_rejected_before_directory_creation(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name) / "run"
        mission, request, result = self.intake_documents()
        mismatched = copy.deepcopy(result)
        mismatched["mission"] = {**mission, "mission_id": "MISSION-DIFFERENT"}
        unsigned = {key: value for key, value in mismatched.items() if key != "normalization_digest"}
        mismatched["normalization_digest"] = digest(unsigned)
        with self.assertRaises(JournalError) as caught:
            RunJournal.initialize(
                root, KEY, "RUN-PERSIST-INTAKE-003", "0.6.0-dev.1", VERSIONS,
                mission, CASE, "2026-11-06T17:00:00Z",
                intake_request=request, intake_result=mismatched,
            )
        self.assertEqual(caught.exception.code, "INTAKE_BINDING_ERROR")
        self.assertFalse(root.exists())

    def test_complete_fixed_stage_graph(self):
        _, journal = self.journal()
        self.plan(journal)
        journal.record(
            "HIVE_COMPLETED", "ACTIVE", "HIVE_COMPLETED", "hive_result.json",
            {"status": "COMPLETED", "messages": []}, "2026-11-06T17:02:00Z",
        )
        state = journal.record(
            "GOVERNANCE_COMPLETED", "COMPLETED", "GOVERNANCE_COMPLETED", "final_result.json",
            {"status": "PASS", "governance": {"decision": "ALLOW"}}, "2026-11-06T17:03:00Z",
        )
        self.assertEqual(state["status"], "COMPLETED")
        self.assertEqual(journal.verify()["artifact_count"], 5)

    def test_planner_can_stop_terminally(self):
        _, journal = self.journal()
        state = journal.record(
            "PLANNER_STOPPED", "COMPLETED", "PLANNER_STOPPED", "planner_result.json",
            {"status": "NEEDS_INPUT"}, "2026-11-06T17:01:00Z",
        )
        self.assertEqual(state["stage"], "PLANNER_STOPPED")
        self.assertEqual(state["status"], "COMPLETED")

    def test_interrupt_and_resume_preserve_stage(self):
        _, journal = self.journal()
        self.plan(journal)
        interrupted = journal.interrupt("operator checkpoint", "2026-11-06T17:02:00Z")
        self.assertEqual(interrupted["stage"], "PLAN_READY")
        self.assertEqual(interrupted["status"], "INTERRUPTED")
        resumed = journal.resume("2026-11-06T17:03:00Z")
        self.assertEqual(resumed["stage"], "PLAN_READY")
        self.assertEqual(resumed["status"], "ACTIVE")

    def test_verification_counts_events_for_replay_detection(self):
        _, journal = self.journal()
        self.plan(journal)
        journal.interrupt("operator checkpoint", "2026-11-06T17:02:00Z")
        journal.resume("2026-11-06T17:03:00Z")
        counts = journal.verify()["event_type_counts"]
        self.assertEqual(counts["MISSION_ACCEPTED"], 1)
        self.assertEqual(counts["PLAN_READY"], 1)
        self.assertEqual(counts["RUN_INTERRUPTED"], 1)
        self.assertEqual(counts["RUN_RESUMED"], 1)

    def test_human_approval_is_bound_to_exact_plan(self):
        _, journal = self.journal()
        self.plan(journal)
        journal.interrupt("human gate", "2026-11-06T17:02:00Z")
        plan_id = journal.read_artifact("planner_result.json")["hive_plan"]["plan_id"]
        state = journal.record_human_approval({
            "schema_version": "0.1",
            "decision": "APPROVE",
            "reviewer_id": "LOCAL-OPERATOR-001",
            "rationale": "The bounded local plan matches the supplied mission.",
            "approved_at_utc": "2026-11-06T17:03:00Z",
            "plan_id": plan_id,
        }, "2026-11-06T17:03:00Z")
        self.assertEqual(state["status"], "INTERRUPTED")
        self.assertEqual(journal.verify()["artifact_count"], 4)

    def test_human_approval_requires_reviewer_and_rationale(self):
        _, journal = self.journal()
        self.plan(journal)
        journal.interrupt("human gate", "2026-11-06T17:02:00Z")
        plan_id = journal.read_artifact("planner_result.json")["hive_plan"]["plan_id"]
        with self.assertRaises(JournalError) as caught:
            journal.record_human_approval({
                "schema_version": "0.1", "decision": "APPROVE", "reviewer_id": "",
                "rationale": "", "approved_at_utc": "2026-11-06T17:03:00Z", "plan_id": plan_id,
            }, "2026-11-06T17:03:00Z")
        self.assertEqual(caught.exception.code, "HUMAN_APPROVAL_CONTRACT_ERROR")

    def test_human_approval_is_rejected_outside_plan_gate(self):
        _, journal = self.journal()
        with self.assertRaises(JournalError) as caught:
            journal.record_human_approval({}, "2026-11-06T17:01:00Z")
        self.assertEqual(caught.exception.code, "HUMAN_APPROVAL_STAGE_ERROR")

    def test_human_approval_cannot_bind_another_plan(self):
        _, journal = self.journal()
        self.plan(journal)
        journal.interrupt("human gate", "2026-11-06T17:02:00Z")
        with self.assertRaises(JournalError) as caught:
            journal.record_human_approval({
                "schema_version": "0.1", "decision": "APPROVE", "reviewer_id": "LOCAL-OPERATOR-001",
                "rationale": "Reviewed.", "approved_at_utc": "2026-11-06T17:03:00Z",
                "plan_id": "sha256:" + "9" * 64,
            }, "2026-11-06T17:03:00Z")
        self.assertEqual(caught.exception.code, "HUMAN_APPROVAL_BINDING_ERROR")

    def test_record_while_interrupted_is_blocked(self):
        _, journal = self.journal()
        self.plan(journal)
        journal.interrupt("pause", "2026-11-06T17:02:00Z")
        with self.assertRaises(JournalError) as caught:
            journal.record(
                "HIVE_COMPLETED", "ACTIVE", "HIVE_COMPLETED", "hive_result.json",
                {"status": "COMPLETED"}, "2026-11-06T17:03:00Z",
            )
        self.assertEqual(caught.exception.code, "RUN_NOT_ACTIVE")

    def test_stage_skip_is_blocked(self):
        _, journal = self.journal()
        with self.assertRaises(JournalError) as caught:
            journal.record(
                "HIVE_COMPLETED", "ACTIVE", "HIVE_COMPLETED", "hive_result.json",
                {"status": "COMPLETED"}, "2026-11-06T17:01:00Z",
            )
        self.assertEqual(caught.exception.code, "STAGE_TRANSITION_ERROR")

    def test_completed_run_cannot_be_resumed(self):
        _, journal = self.journal()
        journal.record(
            "PLANNER_STOPPED", "COMPLETED", "PLANNER_STOPPED", "planner_result.json",
            {"status": "NEEDS_INPUT"}, "2026-11-06T17:01:00Z",
        )
        with self.assertRaises(JournalError) as caught:
            journal.resume("2026-11-06T17:02:00Z")
        self.assertEqual(caught.exception.code, "RESUME_ERROR")

    def test_wrong_authentication_key_is_rejected(self):
        root, _ = self.journal()
        with self.assertRaises(JournalError) as caught:
            RunJournal.load(root, b"another-valid-local-test-key-0002")
        self.assertEqual(caught.exception.code, "STATE_AUTH_ERROR")

    def test_platform_version_drift_is_rejected(self):
        root, _ = self.journal()
        with self.assertRaises(JournalError) as caught:
            RunJournal.load(root, KEY, expected_platform_version="0.6.0-dev.2")
        self.assertEqual(caught.exception.code, "VERSION_DRIFT")

    def test_component_version_drift_is_rejected(self):
        root, _ = self.journal()
        changed = dict(VERSIONS, ruche="0.2.0")
        with self.assertRaises(JournalError) as caught:
            RunJournal.load(root, KEY, expected_component_versions=changed)
        self.assertEqual(caught.exception.code, "VERSION_DRIFT")

    def test_artifact_tampering_is_rejected(self):
        root, _ = self.journal()
        (root / "artifacts" / "mission.json").write_text('{"mission_id":"TAMPERED"}\n', encoding="utf-8")
        with self.assertRaises(JournalError) as caught:
            RunJournal.load(root, KEY)
        self.assertEqual(caught.exception.code, "MANIFEST_COVERAGE_ERROR")

    def test_rehashed_artifact_tampering_still_fails_manifest_authentication(self):
        root, _ = self.journal()
        artifact = root / "artifacts" / "mission.json"
        artifact.write_text('{"mission_id":"REHASHED-TAMPER"}\n', encoding="utf-8")
        manifest_path = root / "artifact_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for entry in manifest["entries"]:
            if entry["path"] == "artifacts/mission.json":
                entry["sha256"] = "sha256:" + hashlib.sha256(artifact.read_bytes()).hexdigest()
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaises(JournalError) as caught:
            RunJournal.load(root, KEY)
        self.assertEqual(caught.exception.code, "MANIFEST_AUTH_ERROR")

    def test_state_tampering_is_rejected(self):
        root, _ = self.journal()
        state_path = root / "state.json"
        state = json.loads(state_path.read_text(encoding="utf-8"))
        state["stage"] = "GOVERNANCE_COMPLETED"
        state_path.write_text(json.dumps(state), encoding="utf-8")
        with self.assertRaises(JournalError) as caught:
            RunJournal.load(root, KEY)
        self.assertEqual(caught.exception.code, "STATE_AUTH_ERROR")

    def test_audit_event_tampering_is_rejected(self):
        root, _ = self.journal()
        audit_path = root / "audit_chain.json"
        audit = json.loads(audit_path.read_text(encoding="utf-8"))
        audit["events"][0]["event_type"] = "TAMPERED"
        audit_path.write_text(json.dumps(audit), encoding="utf-8")
        with self.assertRaises(JournalError) as caught:
            RunJournal.load(root, KEY)
        self.assertEqual(caught.exception.code, "AUDIT_AUTH_ERROR")

    def test_unexpected_file_is_rejected(self):
        root, _ = self.journal()
        (root / "surprise.txt").write_text("unexpected", encoding="utf-8")
        with self.assertRaises(JournalError) as caught:
            RunJournal.load(root, KEY)
        self.assertEqual(caught.exception.code, "JOURNAL_STRUCTURE_ERROR")

    def test_existing_run_directory_is_not_overwritten(self):
        root, _ = self.journal()
        with self.assertRaises(JournalError) as caught:
            RunJournal.initialize(
                root, KEY, "RUN-PERSIST-002", "0.6.0-dev.1", VERSIONS,
                MISSION, CASE, "2026-11-06T17:04:00Z",
            )
        self.assertEqual(caught.exception.code, "RUN_DIRECTORY_EXISTS")


if __name__ == "__main__":
    unittest.main()
