from __future__ import annotations

import json
import hashlib
import os
import stat
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from axiom_mission_control import MissionControlError, MissionControlService
from axiom_mission_control.server import create_server, load_or_create_key


KEY = b"axiom-mission-control-test-key-0001"
TOKEN = "mission-control-session-token-00000001"


class ServiceTests(unittest.TestCase):
    def service(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        return MissionControlService(Path(holder.name), KEY), Path(holder.name)

    def test_new_journal_key_is_created_with_private_permissions(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        target = Path(holder.name) / "mission-control.key"
        key = load_or_create_key(target)
        self.assertEqual(len(key), 32)
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)

    def test_existing_overexposed_journal_key_is_rejected(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        target = Path(holder.name) / "mission-control.key"
        target.write_bytes(KEY)
        os.chmod(target, 0o644)
        with self.assertRaises(MissionControlError) as caught:
            load_or_create_key(target)
        self.assertEqual(caught.exception.code, "KEY_PERMISSION_ERROR")

    def test_start_stops_at_human_plan_gate(self):
        service, _ = self.service()
        example = service.example()
        run = service.start(example["mission"], example["case_file"])
        self.assertEqual(run["status"], "INTERRUPTED")
        self.assertEqual(run["stage"], "PLAN_READY")
        self.assertEqual(run["planner"]["elite_status"], "PASS")
        self.assertTrue(run["actions"]["can_approve"])

    def test_models_expose_only_dedicated_avaso_billing(self):
        service, _ = self.service()
        models = service.models()
        self.assertEqual(models["count"], 1)
        self.assertEqual(models["models"][0]["model_id"], "AVASO_BILLING_V0_1")
        self.assertFalse(models["models"][0]["external_actions_allowed"])

    def test_natural_language_intake_requires_period(self):
        service, _ = self.service()
        result = service.intake("Prépare la facturation AVASO.", "AVASO_BILLING_V0_1")
        self.assertEqual(result["status"], "NEEDS_INPUT")
        self.assertIsNone(result["mission"])

    def test_natural_language_avaso_run_uses_dedicated_runtime_and_artifacts(self):
        service, _ = self.service()
        run = service.start_text(
            "Prépare la facturation AVASO de novembre 2026.",
            "AVASO_BILLING_V0_1",
        )
        self.assertEqual(run["stage"], "PLAN_READY")
        self.assertEqual(run["dossier"]["mission_profile"], "AVASO_BILLING_V0_1")
        self.assertEqual(run["planner"]["agents"], [
            "AVASO_REQUEST_ANALYST",
            "AVASO_FET_RECONCILER",
            "AVASO_BILLING_CONTROLLER",
            "AVASO_BILLING_REPORTER",
        ])
        self.assertIn("intake_request.json", run["available_artifacts"])
        self.assertIn("intake_result.json", run["available_artifacts"])
        run = service.approve(run["run_id"], "LOCAL-REVIEWER", "Dedicated AVASO plan reviewed.")
        self.assertEqual(run["hive"]["decision"], "REVIEW")
        self.assertEqual([item["agent_id"] for item in run["agents"]], [
            "AVASO_REQUEST_ANALYST",
            "AVASO_FET_RECONCILER",
            "AVASO_BILLING_CONTROLLER",
            "AVASO_BILLING_REPORTER",
        ])

    def test_human_identity_and_rationale_are_never_invented(self):
        service, _ = self.service()
        example = service.example()
        run = service.start(example["mission"], example["case_file"])
        with self.assertRaises(MissionControlError) as caught:
            service.approve(run["run_id"], "", "")
        self.assertEqual(caught.exception.code, "APPROVAL_ERROR")
        inspected = service.inspect(run["run_id"])
        self.assertNotIn("human_approval", inspected)

    def test_plan_cannot_resume_without_human_approval(self):
        service, _ = self.service()
        example = service.example()
        run = service.start(example["mission"], example["case_file"])
        with self.assertRaises(MissionControlError) as caught:
            service.resume(run["run_id"])
        self.assertEqual(caught.exception.code, "HUMAN_APPROVAL_REQUIRED")

    def test_approval_executes_ruche_then_stops_before_governance(self):
        service, _ = self.service()
        example = service.example()
        run = service.start(example["mission"], example["case_file"])
        run = service.approve(run["run_id"], "LOCAL-REVIEWER-001", "Bounded plan reviewed.")
        self.assertEqual(run["status"], "INTERRUPTED")
        self.assertEqual(run["stage"], "HIVE_COMPLETED")
        self.assertEqual(run["human_approval"]["reviewer_id"], "LOCAL-REVIEWER-001")
        self.assertEqual(run["hive"]["status"], "COMPLETED")
        self.assertTrue(run["actions"]["can_resume"])

    def test_final_resume_persists_governance_decision(self):
        service, _ = self.service()
        example = service.example()
        run = service.start(example["mission"], example["case_file"])
        service.approve(run["run_id"], "LOCAL-REVIEWER-001", "Bounded plan reviewed.")
        final = service.resume(run["run_id"])
        self.assertEqual(final["status"], "COMPLETED")
        self.assertEqual(final["stage"], "GOVERNANCE_COMPLETED")
        self.assertEqual(final["final"]["governance_decision"], "REVIEW")
        self.assertTrue(final["final"]["hive_plan_bound"])

    def test_duplicate_exact_mission_is_not_overwritten(self):
        service, _ = self.service()
        example = service.example()
        service.start(example["mission"], example["case_file"])
        with self.assertRaises(MissionControlError) as caught:
            service.start(example["mission"], example["case_file"])
        self.assertEqual(caught.exception.code, "RUN_EXISTS")

    def test_artifact_path_is_closed(self):
        service, _ = self.service()
        with self.assertRaises(MissionControlError) as caught:
            service.artifact("RUN-PERSIST-0000000000000000", "../../secret")
        self.assertEqual(caught.exception.code, "ARTIFACT_ERROR")

    def test_invalid_tampered_run_remains_visible_as_invalid(self):
        service, root = self.service()
        example = service.example()
        run = service.start(example["mission"], example["case_file"])
        state = root / run["run_id"] / "state.json"
        document = json.loads(state.read_text(encoding="utf-8"))
        document["stage"] = "TAMPERED"
        state.write_text(json.dumps(document), encoding="utf-8")
        listed = service.list_runs()["runs"][0]
        self.assertEqual(listed["status"], "INVALID")
        self.assertEqual(listed["stage"], "INTEGRITY_ERROR")

    def test_journal_key_is_never_persisted(self):
        service, root = self.service()
        example = service.example()
        service.start(example["mission"], example["case_file"])
        serialized = b"".join(path.read_bytes() for path in root.rglob("*") if path.is_file())
        self.assertNotIn(KEY, serialized)

    def test_inspection_exposes_dossier_hashes_and_authenticated_timeline(self):
        service, _ = self.service()
        example = service.example()
        run = service.start(example["mission"], example["case_file"])
        self.assertEqual(run["dossier"]["signal_count"], 6)
        self.assertEqual(run["dossier"]["hypothesis_count"], 2)
        self.assertTrue(run["dossier"]["mission_digest"].startswith("sha256:"))
        self.assertTrue(run["proofs"]["manifest_digest"].startswith("sha256:"))
        self.assertEqual(run["timeline"][-1]["event_type"], "RUN_INTERRUPTED")
        self.assertTrue(all(item["event_digest"].startswith("sha256:") for item in run["timeline"]))

    def test_hive_agents_and_direct_messages_remain_auditable(self):
        service, _ = self.service()
        example = service.example()
        run = service.start(example["mission"], example["case_file"])
        run = service.approve(run["run_id"], "LOCAL-REVIEWER", "Exact plan reviewed.")
        self.assertEqual([item["agent_id"] for item in run["agents"]], [
            "SENTINEL", "ANALYST", "CONTRADICTOR", "BRIEFING",
        ])
        self.assertTrue(all(item["audit_chain_verified"] for item in run["agents"]))
        self.assertEqual(len(run["messages"]), 5)
        self.assertTrue(all(item["payload_digest"].startswith("sha256:") for item in run["messages"]))
        self.assertEqual(run["messages"][1]["previous_message_hash"], run["messages"][0]["message_hash"])

    def test_final_inspection_exposes_authenticated_anti_replay_proof(self):
        service, _ = self.service()
        example = service.example()
        run = service.start(example["mission"], example["case_file"])
        service.approve(run["run_id"], "LOCAL-REVIEWER", "Exact plan reviewed.")
        final = service.resume(run["run_id"])
        proof = final["anti_replay"]
        self.assertTrue(proof["final_attestation_available"])
        self.assertEqual(proof["plan_event_count"], 1)
        self.assertEqual(proof["hive_event_count"], 1)
        self.assertTrue(proof["no_completed_stage_reexecution"])
        self.assertTrue(proof["resumed_without_agent_reexecution"])

    def test_verified_export_is_self_contained_and_key_free(self):
        service, root = self.service()
        example = service.example()
        run = service.start(example["mission"], example["case_file"])
        bundle = service.export_proof_bundle(run["run_id"])
        digest = bundle.pop("bundle_digest")
        encoded = json.dumps(
            bundle, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        self.assertEqual(digest, "sha256:" + hashlib.sha256(encoded).hexdigest())
        serialized = json.dumps(bundle, ensure_ascii=False)
        self.assertNotIn(KEY.decode("utf-8"), serialized)
        self.assertNotIn(str(root), serialized)
        self.assertEqual(bundle["verification"]["status"], "PASS")
        self.assertEqual(set(bundle["artifacts"]), {"mission.json", "case_file.json", "planner_result.json"})

    def test_abrupt_checkpoint_recovery_is_exact_confirmed_and_does_not_cross_gate(self):
        service, _ = self.service()
        example = service.example()
        with patch("axiom_mission_control.service.RunJournal.interrupt", side_effect=SystemExit(91)):
            with self.assertRaises(SystemExit):
                service.start(example["mission"], example["case_file"])
        run_id = service._run_id(example["mission"], example["case_file"])
        active = service.inspect(run_id)
        self.assertTrue(active["actions"]["can_recover"])
        with self.assertRaises(MissionControlError) as unconfirmed:
            service.recover_checkpoint(run_id, active["stage"], active["proofs"]["event_tip"], False)
        self.assertEqual(unconfirmed.exception.code, "RECOVERY_CONFIRMATION_ERROR")
        with self.assertRaises(MissionControlError) as wrong_tip:
            service.recover_checkpoint(run_id, active["stage"], "sha256:wrong", True)
        self.assertEqual(wrong_tip.exception.code, "RECOVERY_BINDING_ERROR")
        recovered = service.recover_checkpoint(
            run_id, active["stage"], active["proofs"]["event_tip"], True
        )
        self.assertEqual(recovered["status"], "INTERRUPTED")
        self.assertEqual(recovered["stage"], "PLAN_READY")
        self.assertTrue(recovered["actions"]["can_approve"])
        self.assertNotIn("hive", recovered)
        self.assertEqual(recovered["timeline"][-1]["payload"]["reason"], "ABRUPT_PROCESS_TERMINATION_CONFIRMED")


class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.holder = tempfile.TemporaryDirectory()
        self.addCleanup(self.holder.cleanup)
        service = MissionControlService(Path(self.holder.name), KEY)
        self.server = create_server(service, port=0, session_token=TOKEN)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.base = "http://127.0.0.1:%d" % self.server.server_address[1]

    def request(self, path, method="GET", document=None, token=None, host=None):
        data = None if document is None else json.dumps(document).encode("utf-8")
        headers = {}
        if data is not None:
            headers["Content-Type"] = "application/json"
        if token is not None:
            headers["X-AXIOM-Token"] = token
        if host is not None:
            headers["Host"] = host
        request = Request(self.base + path, data=data, headers=headers, method=method)
        try:
            with urlopen(request, timeout=5) as response:
                return response.status, response.headers, response.read()
        except HTTPError as error:
            status, response_headers, body = error.code, error.headers, error.read()
            error.close()
            return status, response_headers, body

    def test_health_is_loopback_only_and_has_security_headers(self):
        status, headers, body = self.request("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["network_scope"], "LOOPBACK_ONLY")
        self.assertEqual(headers["X-Frame-Options"], "DENY")
        self.assertIn("default-src 'self'", headers["Content-Security-Policy"])

    def test_main_page_receives_session_token_without_inline_script(self):
        status, _, body = self.request("/")
        text = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn(TOKEN, text)
        self.assertIn('<script src="/app.js" defer></script>', text)

    def test_mutation_without_session_token_is_forbidden(self):
        status, _, body = self.request("/api/runs", "POST", {})
        self.assertEqual(status, 403)
        self.assertEqual(json.loads(body)["error"]["code"], "SESSION_AUTH_ERROR")

    def test_nonlocal_host_header_is_forbidden(self):
        status, _, body = self.request("/api/health", host="evil.example")
        self.assertEqual(status, 403)
        self.assertEqual(json.loads(body)["error"]["code"], "HOST_ERROR")

    def test_external_bind_address_is_rejected(self):
        with self.assertRaises(MissionControlError) as caught:
            create_server(self.server.service, host="0.0.0.0", port=0, session_token=TOKEN)
        self.assertEqual(caught.exception.code, "BIND_ERROR")

    def test_http_start_approve_resume_flow(self):
        _, _, example_body = self.request("/api/example")
        example = json.loads(example_body)
        status, _, started_body = self.request(
            "/api/runs", "POST", example, token=TOKEN
        )
        started = json.loads(started_body)
        self.assertEqual(status, 201)
        self.assertEqual(started["stage"], "PLAN_READY")
        run_id = started["run_id"]
        status, _, approved_body = self.request(
            "/api/runs/%s/approve" % run_id,
            "POST",
            {"reviewer_id": "HTTP-REVIEWER", "rationale": "Reviewed exact plan."},
            token=TOKEN,
        )
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(approved_body)["stage"], "HIVE_COMPLETED")
        status, _, final_body = self.request(
            "/api/runs/%s/resume" % run_id, "POST", {}, token=TOKEN
        )
        final = json.loads(final_body)
        self.assertEqual(status, 200)
        self.assertEqual(final["stage"], "GOVERNANCE_COMPLETED")
        self.assertEqual(final["final"]["governance_decision"], "REVIEW")

    def test_http_natural_language_intake_and_start(self):
        status, _, models_body = self.request("/api/models")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(models_body)["models"][0]["model_id"], "AVASO_BILLING_V0_1")
        document = {
            "text": "Prépare la facturation AVASO de novembre 2026.",
            "model_id": "AVASO_BILLING_V0_1",
        }
        status, _, intake_body = self.request("/api/intake", "POST", document, token=TOKEN)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(intake_body)["status"], "READY")
        status, _, run_body = self.request("/api/runs/from-text", "POST", document, token=TOKEN)
        self.assertEqual(status, 201)
        run = json.loads(run_body)
        self.assertEqual(run["stage"], "PLAN_READY")
        self.assertEqual(run["dossier"]["mission_profile"], "AVASO_BILLING_V0_1")

    def test_http_export_has_download_contract_and_verified_bundle(self):
        _, _, example_body = self.request("/api/example")
        status, _, started_body = self.request(
            "/api/runs", "POST", json.loads(example_body), token=TOKEN
        )
        self.assertEqual(status, 201)
        run_id = json.loads(started_body)["run_id"]
        status, headers, body = self.request("/api/runs/%s/export" % run_id)
        self.assertEqual(status, 200)
        self.assertEqual(
            headers["Content-Disposition"],
            'attachment; filename="%s-proof-bundle.json"' % run_id,
        )
        bundle = json.loads(body)
        self.assertEqual(bundle["export_type"], "AXIOM_LOCAL_VERIFIED_PROOF_BUNDLE")
        self.assertEqual(bundle["verification"]["status"], "PASS")
        self.assertTrue(bundle["bundle_digest"].startswith("sha256:"))

    def test_http_recovery_requires_token_exact_binding_and_confirmation(self):
        example = self.server.service.example()
        with patch("axiom_mission_control.service.RunJournal.interrupt", side_effect=SystemExit(91)):
            with self.assertRaises(SystemExit):
                self.server.service.start(example["mission"], example["case_file"])
        run_id = self.server.service._run_id(example["mission"], example["case_file"])
        active = self.server.service.inspect(run_id)
        body = {
            "expected_stage": active["stage"],
            "expected_event_tip": active["proofs"]["event_tip"],
            "termination_confirmed": True,
        }
        status, _, response = self.request(
            "/api/runs/%s/recover" % run_id, "POST", body
        )
        self.assertEqual(status, 403)
        self.assertEqual(json.loads(response)["error"]["code"], "SESSION_AUTH_ERROR")
        status, _, response = self.request(
            "/api/runs/%s/recover" % run_id, "POST", body, token=TOKEN
        )
        self.assertEqual(status, 200)
        recovered = json.loads(response)
        self.assertEqual(recovered["status"], "INTERRUPTED")
        self.assertTrue(recovered["actions"]["can_approve"])


if __name__ == "__main__":
    unittest.main()
