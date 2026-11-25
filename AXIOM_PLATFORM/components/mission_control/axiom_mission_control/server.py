from __future__ import annotations

import argparse
import hmac
import json
import os
import re
import secrets
import stat
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from .errors import MissionControlError
from .service import MissionControlService, RUN_ID_PATTERN


ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "static"
MAX_REQUEST_BYTES = 1024 * 1024


class MissionControlHTTPServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, handler, service, session_token):
        super().__init__(address, handler)
        self.service = service
        self.session_token = session_token


class MissionControlHandler(BaseHTTPRequestHandler):
    server_version = "AXIOM-Mission-Control/0.3"
    sys_version = ""

    @property
    def app(self) -> MissionControlHTTPServer:
        return self.server  # type: ignore[return-value]

    def log_message(self, format, *args):
        return

    def _security_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; "
            "img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
        )

    def _host_allowed(self) -> bool:
        value = self.headers.get("Host", "")
        host = value.rsplit(":", 1)[0] if value.count(":") == 1 else value
        return host in {"127.0.0.1", "localhost"}

    def _send(
        self, status: int, body: bytes, content_type: str,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        self.send_response(status)
        self._security_headers()
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for name, value in (extra_headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, document: Any) -> None:
        body = (json.dumps(document, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8")

    def _proof_download(self, run_id: str) -> None:
        document = self.app.service.export_proof_bundle(run_id)
        body = (json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
        self._send(
            200,
            body,
            "application/json; charset=utf-8",
            {"Content-Disposition": 'attachment; filename="%s-proof-bundle.json"' % run_id},
        )

    def _error(self, error: MissionControlError) -> None:
        self._json(error.http_status, {"status": "ERROR", "error": error.to_dict()})

    def _path(self) -> str:
        raw = urlsplit(self.path).path
        path = unquote(raw)
        if ".." in path.split("/"):
            raise MissionControlError("PATH_ERROR", "Path traversal is forbidden", 404)
        return path

    def _body(self) -> dict[str, Any]:
        content_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
        if content_type != "application/json":
            raise MissionControlError("CONTENT_TYPE_ERROR", "application/json is required", 415)
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError as error:
            raise MissionControlError("REQUEST_SIZE_ERROR", "Content-Length is invalid", 411) from error
        if not 0 <= length <= MAX_REQUEST_BYTES:
            raise MissionControlError("REQUEST_SIZE_ERROR", "Request body is too large", 413)
        try:
            document = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError) as error:
            raise MissionControlError("JSON_ERROR", "Request body is not valid JSON") from error
        if not isinstance(document, dict):
            raise MissionControlError("JSON_ERROR", "Request body must be a JSON object")
        return document

    def _authorize_mutation(self) -> None:
        supplied = self.headers.get("X-AXIOM-Token", "")
        if not supplied or not hmac.compare_digest(supplied, self.app.session_token):
            raise MissionControlError("SESSION_AUTH_ERROR", "Mission Control session token is invalid", 403)

    def do_GET(self):
        try:
            if not self._host_allowed():
                raise MissionControlError("HOST_ERROR", "Only the local Mission Control host is allowed", 403)
            path = self._path()
            if path == "/":
                source = (STATIC / "index.html").read_text(encoding="utf-8")
                body = source.replace("__AXIOM_SESSION_TOKEN__", self.app.session_token).encode("utf-8")
                self._send(200, body, "text/html; charset=utf-8")
                return
            if path in {"/app.css", "/app.js"}:
                target = STATIC / path[1:]
                content_type = "text/css; charset=utf-8" if path.endswith(".css") else "text/javascript; charset=utf-8"
                self._send(200, target.read_bytes(), content_type)
                return
            if path == "/api/health":
                self._json(200, {"status": "PASS", "service": "AXIOM_MISSION_CONTROL", "network_scope": "LOOPBACK_ONLY"})
                return
            if path == "/api/example":
                self._json(200, self.app.service.example())
                return
            if path == "/api/models":
                self._json(200, self.app.service.models())
                return
            if path == "/api/runs":
                self._json(200, self.app.service.list_runs())
                return
            match = re.fullmatch(r"/api/runs/(RUN-PERSIST-[0-9A-F]{16})", path)
            if match:
                self._json(200, self.app.service.inspect(match.group(1)))
                return
            match = re.fullmatch(r"/api/runs/(RUN-PERSIST-[0-9A-F]{16})/export", path)
            if match:
                self._proof_download(match.group(1))
                return
            match = re.fullmatch(
                r"/api/runs/(RUN-PERSIST-[0-9A-F]{16})/artifacts/([a-z][a-z0-9_]*\.json)", path
            )
            if match:
                self._json(200, self.app.service.artifact(match.group(1), match.group(2)))
                return
            raise MissionControlError("NOT_FOUND", "Route not found", 404)
        except MissionControlError as error:
            self._error(error)
        except Exception:
            self._error(MissionControlError("INTERNAL_ERROR", "Mission Control failed safely", 500))

    def do_POST(self):
        try:
            if not self._host_allowed():
                raise MissionControlError("HOST_ERROR", "Only the local Mission Control host is allowed", 403)
            self._authorize_mutation()
            path = self._path()
            document = self._body()
            if path == "/api/intake":
                if set(document) != {"text", "model_id"}:
                    raise MissionControlError("INTAKE_INPUT_ERROR", "text and model_id are required")
                self._json(200, self.app.service.intake(document["text"], document["model_id"]))
                return
            if path == "/api/runs/from-text":
                if set(document) != {"text", "model_id"}:
                    raise MissionControlError("INTAKE_INPUT_ERROR", "text and model_id are required")
                self._json(201, self.app.service.start_text(document["text"], document["model_id"]))
                return
            if path == "/api/runs":
                if set(document) != {"mission", "case_file"}:
                    raise MissionControlError("INPUT_ERROR", "mission and case_file are required")
                self._json(201, self.app.service.start(document["mission"], document["case_file"]))
                return
            approve = re.fullmatch(r"/api/runs/(RUN-PERSIST-[0-9A-F]{16})/approve", path)
            if approve:
                if set(document) != {"reviewer_id", "rationale"}:
                    raise MissionControlError("APPROVAL_ERROR", "reviewer_id and rationale are required")
                self._json(200, self.app.service.approve(
                    approve.group(1), document["reviewer_id"], document["rationale"]
                ))
                return
            resume = re.fullmatch(r"/api/runs/(RUN-PERSIST-[0-9A-F]{16})/resume", path)
            if resume:
                if document:
                    raise MissionControlError("INPUT_ERROR", "Resume body must be empty")
                self._json(200, self.app.service.resume(resume.group(1)))
                return
            recover = re.fullmatch(r"/api/runs/(RUN-PERSIST-[0-9A-F]{16})/recover", path)
            if recover:
                if set(document) != {"expected_stage", "expected_event_tip", "termination_confirmed"}:
                    raise MissionControlError(
                        "RECOVERY_INPUT_ERROR",
                        "expected_stage, expected_event_tip and termination_confirmed are required",
                    )
                self._json(200, self.app.service.recover_checkpoint(
                    recover.group(1),
                    document["expected_stage"],
                    document["expected_event_tip"],
                    document["termination_confirmed"],
                ))
                return
            raise MissionControlError("NOT_FOUND", "Route not found", 404)
        except MissionControlError as error:
            self._error(error)
        except Exception:
            self._error(MissionControlError("INTERNAL_ERROR", "Mission Control failed safely", 500))


def create_server(
    service: MissionControlService,
    host: str = "127.0.0.1",
    port: int = 8765,
    session_token: str | None = None,
) -> MissionControlHTTPServer:
    if host != "127.0.0.1":
        raise MissionControlError("BIND_ERROR", "Mission Control may bind only to 127.0.0.1")
    if not isinstance(port, int) or not 0 <= port <= 65535:
        raise MissionControlError("BIND_ERROR", "Port is invalid")
    token = session_token or secrets.token_urlsafe(32)
    if len(token) < 24:
        raise MissionControlError("SESSION_AUTH_ERROR", "Session token is too short")
    return MissionControlHTTPServer((host, port), MissionControlHandler, service, token)


def load_or_create_key(path: Path) -> bytes:
    target = Path(path).expanduser().resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        metadata = target.stat()
        if not stat.S_ISREG(metadata.st_mode):
            raise MissionControlError("KEY_ERROR", "Journal key path is not a regular file")
        if stat.S_IMODE(metadata.st_mode) & 0o077:
            raise MissionControlError(
                "KEY_PERMISSION_ERROR",
                "Journal key file must not be accessible by group or other users",
            )
        key = target.read_bytes()
    else:
        key = secrets.token_bytes(32)
        descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(key)
        if stat.S_IMODE(target.stat().st_mode) != 0o600:
            raise MissionControlError("KEY_PERMISSION_ERROR", "Journal key file mode is not 0600")
    if len(key) < 16:
        raise MissionControlError("KEY_ERROR", "Journal key file is too short")
    return key


def main() -> int:
    parser = argparse.ArgumentParser(description="AXIOM Mission Control local")
    parser.add_argument("--storage", type=Path, default=Path.cwd() / "axiom-local-runs")
    parser.add_argument("--key-file", type=Path, default=Path("~/.axiom/mission-control.key"))
    parser.add_argument("--port", type=int, default=8765)
    arguments = parser.parse_args()
    service = MissionControlService(arguments.storage, load_or_create_key(arguments.key_file))
    server = create_server(service, port=arguments.port)
    host, port = server.server_address
    print("AXIOM_MISSION_CONTROL=READY url=http://%s:%d scope=LOOPBACK_ONLY" % (host, port))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0
