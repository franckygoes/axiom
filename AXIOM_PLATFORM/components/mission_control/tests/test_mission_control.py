from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from axiom_mission_control import MissionControlError, MissionControlService
from axiom_mission_control.server import create_server


KEY = b"axiom-mission-control-test-key-0001"
TOKEN = "mission-control-session-token-00000001"


class ServiceTests(unittest.TestCase):
    def service(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        return MissionControlService(Path(holder.name), KEY), Path(holder.name)

    def test_start_stops_at_human_plan_gate(self):
        service, _ = self.service()
        example = service.example()
        run = service.start(example["mission"], example["case_file"])
        self.assertEqual(run["status"], "INTERRUPTED")
        self.assertEqual(run["stage"], "PLAN_READY")
        self.assertEqual(run["planner"]["elite_status"], "PASS")
        self.assertTrue(run["actions"]["can_approve"])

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


if __name__ == "__main__":
    unittest.main()
