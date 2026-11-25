from __future__ import annotations

import copy
import hmac
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, Optional

from .common import canonical_bytes, digest, file_digest, sign_record, validate_key, verify_record
from .errors import JournalError


STAGES = (
    "MISSION_ACCEPTED",
    "PLAN_READY",
    "PLANNER_STOPPED",
    "HIVE_COMPLETED",
    "GOVERNANCE_COMPLETED",
)
TERMINAL_STAGES = {"PLANNER_STOPPED", "GOVERNANCE_COMPLETED"}
TRANSITIONS = {
    "MISSION_ACCEPTED": {"PLAN_READY", "PLANNER_STOPPED"},
    "PLAN_READY": {"HIVE_COMPLETED"},
    "HIVE_COMPLETED": {"GOVERNANCE_COMPLETED"},
}
STATUSES = {"ACTIVE", "INTERRUPTED", "COMPLETED"}


def _validate_intake_binding(
    intake_request: Any,
    intake_result: Any,
    mission: Dict[str, Any],
    case_file: Dict[str, Any],
) -> None:
    request_fields = {"schema_version", "model_id", "text"}
    result_fields = {
        "schema_version", "model_id", "status", "questions", "request_digest",
        "mission", "case_file", "normalization_digest",
    }
    if not isinstance(mission, dict) or not isinstance(case_file, dict):
        raise JournalError("INTAKE_BINDING_ERROR", "Executable mission and case must be JSON objects")
    if not isinstance(intake_request, dict) or set(intake_request) != request_fields:
        raise JournalError("INTAKE_CONTRACT_ERROR", "Natural-language intake request is invalid")
    if (
        intake_request.get("schema_version") != "0.1"
        or not isinstance(intake_request.get("model_id"), str)
        or not intake_request["model_id"].strip()
        or not isinstance(intake_request.get("text"), str)
        or not intake_request["text"].strip()
        or intake_request["text"] != intake_request["text"].strip()
    ):
        raise JournalError("INTAKE_CONTRACT_ERROR", "Natural-language intake request fields are invalid")
    if not isinstance(intake_result, dict) or set(intake_result) != result_fields:
        raise JournalError("INTAKE_CONTRACT_ERROR", "Natural-language intake result is invalid")
    if (
        intake_result.get("schema_version") != "0.1"
        or intake_result.get("model_id") != intake_request["model_id"]
        or intake_result.get("status") != "READY"
        or intake_result.get("questions") != []
        or intake_result.get("mission") != mission
        or intake_result.get("case_file") != case_file
        or mission.get("mission_profile") != intake_request["model_id"]
    ):
        raise JournalError(
            "INTAKE_BINDING_ERROR",
            "Natural-language intake is not bound to the exact executable mission and case",
        )
    expected_request_digest = digest({
        "text": intake_request["text"],
        "model_id": intake_request["model_id"],
    })
    if not isinstance(intake_result.get("request_digest"), str) or not hmac.compare_digest(
        intake_result["request_digest"], expected_request_digest
    ):
        raise JournalError("INTAKE_BINDING_ERROR", "Natural-language request digest is invalid")
    normalized_payload = {
        key: copy.deepcopy(value)
        for key, value in intake_result.items()
        if key != "normalization_digest"
    }
    expected_normalization_digest = digest(normalized_payload)
    if not isinstance(intake_result.get("normalization_digest"), str) or not hmac.compare_digest(
        intake_result["normalization_digest"], expected_normalization_digest
    ):
        raise JournalError("INTAKE_BINDING_ERROR", "Natural-language normalization digest is invalid")


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise JournalError("JOURNAL_READ_ERROR", "Persistent JSON is unreadable", str(path)) from error


def _write_json(path: Path, document: Any) -> None:
    temporary = path.with_name(path.name + ".tmp")
    data = json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n"
    try:
        temporary.write_text(data, encoding="utf-8")
        os.replace(temporary, path)
    except OSError as error:
        raise JournalError("JOURNAL_WRITE_ERROR", "Persistent JSON could not be written", str(path)) from error


def _artifact_name(value: str) -> str:
    if not isinstance(value, str) or re.fullmatch(r"[a-z][a-z0-9_]*\.json", value) is None:
        raise JournalError("ARTIFACT_NAME_ERROR", "Artifact name is not authorized", str(value))
    return value


class RunJournal:
    """Authenticated local journal for resumable, stage-bounded AXIOM missions."""

    def __init__(self, root: Path, key: bytes) -> None:
        self.root = Path(root).resolve()
        self.key = validate_key(key)
        self.artifacts = self.root / "artifacts"
        self.state_path = self.root / "state.json"
        self.manifest_path = self.root / "artifact_manifest.json"
        self.audit_path = self.root / "audit_chain.json"

    @classmethod
    def initialize(
        cls,
        root: Path,
        key: bytes,
        run_id: str,
        platform_version: str,
        component_versions: Dict[str, str],
        mission: Dict[str, Any],
        case_file: Dict[str, Any],
        timestamp_utc: str,
        intake_request: Optional[Dict[str, Any]] = None,
        intake_result: Optional[Dict[str, Any]] = None,
    ) -> "RunJournal":
        journal = cls(root, key)
        if not isinstance(run_id, str) or re.fullmatch(r"[A-Z0-9][A-Z0-9._-]{7,127}", run_id) is None:
            raise JournalError("RUN_ID_ERROR", "Persistent run identifier is invalid", "run_id")
        if not isinstance(platform_version, str) or not platform_version.strip():
            raise JournalError("VERSION_ERROR", "Platform version is required", "platform_version")
        if (
            not isinstance(component_versions, dict) or not component_versions
            or any(not isinstance(name, str) or not isinstance(version, str) or not version for name, version in component_versions.items())
        ):
            raise JournalError("VERSION_ERROR", "Component versions are invalid", "component_versions")
        if (intake_request is None) != (intake_result is None):
            raise JournalError(
                "INTAKE_BINDING_ERROR",
                "Natural-language intake request and result must be persisted together",
                "intake",
            )
        if intake_request is not None:
            _validate_intake_binding(intake_request, intake_result, mission, case_file)
        if journal.root.exists():
            raise JournalError("RUN_DIRECTORY_EXISTS", "Persistent run directory already exists", str(journal.root))
        try:
            journal.artifacts.mkdir(parents=True)
        except OSError as error:
            raise JournalError("JOURNAL_WRITE_ERROR", "Persistent run directory could not be created", str(journal.root)) from error

        journal._write_artifact_unchecked("mission.json", mission)
        journal._write_artifact_unchecked("case_file.json", case_file)
        if intake_request is not None:
            journal._write_artifact_unchecked("intake_request.json", intake_request)
            journal._write_artifact_unchecked("intake_result.json", intake_result)
        journal._write_manifest(run_id)
        input_bindings = {
            "mission_digest": digest(mission),
            "case_digest": digest(case_file),
        }
        if intake_request is not None:
            input_bindings.update({
                "intake_request_digest": digest(intake_request),
                "intake_result_digest": digest(intake_result),
            })
        event = journal._event(
            run_id=run_id,
            sequence=1,
            event_type="MISSION_ACCEPTED",
            stage="MISSION_ACCEPTED",
            status="ACTIVE",
            previous_event_digest=None,
            timestamp_utc=timestamp_utc,
            payload=copy.deepcopy(input_bindings),
        )
        journal._write_audit(run_id, [event])
        journal._write_state({
            "schema_version": "0.1",
            "run_id": run_id,
            "platform_version": platform_version,
            "component_versions": copy.deepcopy(component_versions),
            "status": "ACTIVE",
            "stage": "MISSION_ACCEPTED",
            "bindings": copy.deepcopy(input_bindings),
            "event_count": 1,
            "event_tip": event["record_digest"],
        })
        journal.verify(expected_platform_version=platform_version, expected_component_versions=component_versions)
        return journal

    @classmethod
    def load(
        cls,
        root: Path,
        key: bytes,
        expected_platform_version: Optional[str] = None,
        expected_component_versions: Optional[Dict[str, str]] = None,
    ) -> "RunJournal":
        journal = cls(root, key)
        journal.verify(expected_platform_version, expected_component_versions)
        return journal

    def _write_artifact_unchecked(self, name: str, document: Any) -> None:
        target = self.artifacts / _artifact_name(name)
        if target.exists():
            raise JournalError("ARTIFACT_EXISTS", "Persistent artifact already exists", name)
        _write_json(target, copy.deepcopy(document))

    def _manifest_entries(self) -> list[Dict[str, str]]:
        return [
            {
                "path": "artifacts/" + path.name,
                "sha256": file_digest(path.read_bytes()),
            }
            for path in sorted(self.artifacts.glob("*.json"))
        ]

    def _write_manifest(self, run_id: str) -> None:
        _write_json(self.manifest_path, sign_record({
            "schema_version": "0.1",
            "run_id": run_id,
            "entries": self._manifest_entries(),
        }, self.key))

    def _event(
        self,
        run_id: str,
        sequence: int,
        event_type: str,
        stage: str,
        status: str,
        previous_event_digest: Optional[str],
        timestamp_utc: str,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        if not isinstance(timestamp_utc, str) or not timestamp_utc.strip():
            raise JournalError("TIMESTAMP_ERROR", "Event timestamp is required", "timestamp_utc")
        return sign_record({
            "schema_version": "0.1",
            "run_id": run_id,
            "sequence": sequence,
            "event_type": event_type,
            "stage": stage,
            "status": status,
            "previous_event_digest": previous_event_digest,
            "timestamp_utc": timestamp_utc,
            "payload": copy.deepcopy(payload),
        }, self.key)

    def _write_audit(self, run_id: str, events: list[Dict[str, Any]]) -> None:
        _write_json(self.audit_path, sign_record({
            "schema_version": "0.1",
            "run_id": run_id,
            "events": copy.deepcopy(events),
        }, self.key))

    def _write_state(self, state: Dict[str, Any]) -> None:
        _write_json(self.state_path, sign_record(copy.deepcopy(state), self.key))

    def state(self) -> Dict[str, Any]:
        document = _load_json(self.state_path)
        if not verify_record(document, self.key):
            raise JournalError("STATE_AUTH_ERROR", "Persistent state authentication failed", "state.json")
        return copy.deepcopy(document)

    def read_artifact(self, name: str) -> Any:
        self.verify()
        return copy.deepcopy(_load_json(self.artifacts / _artifact_name(name)))

    def record(
        self,
        stage: str,
        status: str,
        event_type: str,
        artifact_name: str,
        artifact: Any,
        timestamp_utc: str,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        self.verify()
        state = self.state()
        if state["status"] != "ACTIVE":
            raise JournalError("RUN_NOT_ACTIVE", "Only an active run can record a stage", "status")
        if stage not in TRANSITIONS.get(state["stage"], set()):
            raise JournalError("STAGE_TRANSITION_ERROR", "Persistent stage transition is not authorized", stage)
        if status not in STATUSES or (stage in TERMINAL_STAGES) != (status == "COMPLETED"):
            raise JournalError("STATUS_TRANSITION_ERROR", "Persistent status does not match stage", status)
        self._write_artifact_unchecked(artifact_name, artifact)
        self._write_manifest(state["run_id"])
        audit = _load_json(self.audit_path)
        event_payload = {"artifact": "artifacts/" + artifact_name, "artifact_digest": digest(artifact)}
        event_payload.update(copy.deepcopy(payload or {}))
        event = self._event(
            run_id=state["run_id"],
            sequence=state["event_count"] + 1,
            event_type=event_type,
            stage=stage,
            status=status,
            previous_event_digest=state["event_tip"],
            timestamp_utc=timestamp_utc,
            payload=event_payload,
        )
        events = [*audit["events"], event]
        self._write_audit(state["run_id"], events)
        unsigned_state = {
            key_name: value for key_name, value in state.items() if key_name not in {"record_digest", "auth_tag"}
        }
        unsigned_state.update({
            "stage": stage,
            "status": status,
            "event_count": len(events),
            "event_tip": event["record_digest"],
        })
        self._write_state(unsigned_state)
        self.verify()
        return self.state()

    def interrupt(self, reason: str, timestamp_utc: str) -> Dict[str, Any]:
        self.verify()
        state = self.state()
        if state["status"] != "ACTIVE" or state["stage"] in TERMINAL_STAGES:
            raise JournalError("INTERRUPT_ERROR", "Run cannot be interrupted in its current state", "status")
        if not isinstance(reason, str) or not reason.strip():
            raise JournalError("INTERRUPT_ERROR", "Interruption reason is required", "reason")
        return self._status_event("RUN_INTERRUPTED", "INTERRUPTED", {"reason": reason.strip()}, timestamp_utc)

    def resume(self, timestamp_utc: str) -> Dict[str, Any]:
        self.verify()
        state = self.state()
        if state["status"] != "INTERRUPTED":
            raise JournalError("RESUME_ERROR", "Only an interrupted run can be resumed", "status")
        return self._status_event("RUN_RESUMED", "ACTIVE", {"resume_from": state["stage"]}, timestamp_utc)

    def record_human_approval(self, approval: Dict[str, Any], timestamp_utc: str) -> Dict[str, Any]:
        """Persist an explicit human approval without inventing reviewer identity or intent."""
        self.verify()
        state = self.state()
        if state["status"] != "INTERRUPTED" or state["stage"] != "PLAN_READY":
            raise JournalError(
                "HUMAN_APPROVAL_STAGE_ERROR",
                "Human approval is accepted only at an interrupted PLAN_READY gate",
                "stage",
            )
        fields = {
            "schema_version", "decision", "reviewer_id", "rationale", "approved_at_utc", "plan_id",
        }
        if not isinstance(approval, dict) or set(approval) != fields:
            raise JournalError("HUMAN_APPROVAL_CONTRACT_ERROR", "Human approval fields are invalid")
        if approval.get("schema_version") != "0.1" or approval.get("decision") != "APPROVE":
            raise JournalError("HUMAN_APPROVAL_CONTRACT_ERROR", "Human approval decision is invalid")
        for field in ("reviewer_id", "rationale", "approved_at_utc", "plan_id"):
            if not isinstance(approval.get(field), str) or not approval[field].strip():
                raise JournalError("HUMAN_APPROVAL_CONTRACT_ERROR", "%s is required" % field, field)
        planner = self.read_artifact("planner_result.json")
        expected_plan = (planner.get("hive_plan") or {}).get("plan_id")
        if approval["plan_id"] != expected_plan:
            raise JournalError("HUMAN_APPROVAL_BINDING_ERROR", "Approval is not bound to the exact plan", "plan_id")
        self._write_artifact_unchecked("human_approval.json", approval)
        self._write_manifest(state["run_id"])
        return self._status_event(
            "HUMAN_APPROVAL_RECORDED",
            "INTERRUPTED",
            {
                "approval_digest": digest(approval),
                "plan_id": approval["plan_id"],
                "reviewer_id": approval["reviewer_id"],
            },
            timestamp_utc,
        )

    def _status_event(
        self, event_type: str, status: str, payload: Dict[str, Any], timestamp_utc: str
    ) -> Dict[str, Any]:
        state = self.state()
        audit = _load_json(self.audit_path)
        event = self._event(
            run_id=state["run_id"],
            sequence=state["event_count"] + 1,
            event_type=event_type,
            stage=state["stage"],
            status=status,
            previous_event_digest=state["event_tip"],
            timestamp_utc=timestamp_utc,
            payload=payload,
        )
        events = [*audit["events"], event]
        self._write_audit(state["run_id"], events)
        unsigned_state = {
            key_name: value for key_name, value in state.items() if key_name not in {"record_digest", "auth_tag"}
        }
        unsigned_state.update({
            "status": status,
            "event_count": len(events),
            "event_tip": event["record_digest"],
        })
        self._write_state(unsigned_state)
        self.verify()
        return self.state()

    def verify(
        self,
        expected_platform_version: Optional[str] = None,
        expected_component_versions: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        if not self.root.is_dir() or not self.artifacts.is_dir():
            raise JournalError("JOURNAL_STRUCTURE_ERROR", "Persistent run structure is incomplete", str(self.root))
        for path in self.root.rglob("*"):
            if path.is_symlink():
                raise JournalError("JOURNAL_STRUCTURE_ERROR", "Symbolic links are forbidden", str(path))
        expected_root_files = {"state.json", "artifact_manifest.json", "audit_chain.json"}
        actual_root_files = {path.name for path in self.root.iterdir() if path.is_file()}
        actual_root_dirs = {path.name for path in self.root.iterdir() if path.is_dir()}
        if actual_root_files != expected_root_files or actual_root_dirs != {"artifacts"}:
            raise JournalError("JOURNAL_STRUCTURE_ERROR", "Persistent run contains unexpected paths", str(self.root))

        state = _load_json(self.state_path)
        manifest = _load_json(self.manifest_path)
        audit = _load_json(self.audit_path)
        if not verify_record(state, self.key):
            raise JournalError("STATE_AUTH_ERROR", "Persistent state authentication failed", "state.json")
        if not verify_record(manifest, self.key):
            raise JournalError("MANIFEST_AUTH_ERROR", "Artifact manifest authentication failed", "artifact_manifest.json")
        if not verify_record(audit, self.key):
            raise JournalError("AUDIT_AUTH_ERROR", "Audit container authentication failed", "audit_chain.json")

        state_fields = {
            "schema_version", "run_id", "platform_version", "component_versions", "status", "stage",
            "bindings", "event_count", "event_tip", "record_digest", "auth_tag",
        }
        if set(state) != state_fields or state["schema_version"] != "0.1":
            raise JournalError("STATE_CONTRACT_ERROR", "Persistent state fields are invalid", "state.json")
        if state["stage"] not in STAGES or state["status"] not in STATUSES:
            raise JournalError("STATE_CONTRACT_ERROR", "Persistent state enumeration is invalid", "state.json")
        if (state["stage"] in TERMINAL_STAGES) != (state["status"] == "COMPLETED"):
            raise JournalError("STATE_CONTRACT_ERROR", "Persistent terminal status is inconsistent", "state.json")
        if expected_platform_version is not None and state["platform_version"] != expected_platform_version:
            raise JournalError("VERSION_DRIFT", "Platform version changed since interruption", "platform_version")
        if expected_component_versions is not None and state["component_versions"] != expected_component_versions:
            raise JournalError("VERSION_DRIFT", "Component versions changed since interruption", "component_versions")

        manifest_fields = {"schema_version", "run_id", "entries", "record_digest", "auth_tag"}
        if set(manifest) != manifest_fields or manifest["run_id"] != state["run_id"]:
            raise JournalError("MANIFEST_CONTRACT_ERROR", "Artifact manifest fields are invalid")
        actual_artifacts = sorted(path for path in self.artifacts.iterdir() if path.is_file())
        if any(path.suffix != ".json" for path in actual_artifacts):
            raise JournalError("MANIFEST_COVERAGE_ERROR", "Only JSON artifacts are authorized")
        expected_entries = [
            {"path": "artifacts/" + path.name, "sha256": file_digest(path.read_bytes())}
            for path in actual_artifacts
        ]
        if manifest["entries"] != expected_entries:
            raise JournalError("MANIFEST_COVERAGE_ERROR", "Artifact manifest does not match persistent files")

        audit_fields = {"schema_version", "run_id", "events", "record_digest", "auth_tag"}
        if set(audit) != audit_fields or audit["run_id"] != state["run_id"] or not isinstance(audit["events"], list):
            raise JournalError("AUDIT_CONTRACT_ERROR", "Audit container fields are invalid")
        previous = None
        for index, event in enumerate(audit["events"], start=1):
            if not verify_record(event, self.key):
                raise JournalError("AUDIT_EVENT_AUTH_ERROR", "Audit event authentication failed", "events[%d]" % (index - 1))
            expected_event_fields = {
                "schema_version", "run_id", "sequence", "event_type", "stage", "status",
                "previous_event_digest", "timestamp_utc", "payload", "record_digest", "auth_tag",
            }
            if (
                set(event) != expected_event_fields or event["run_id"] != state["run_id"]
                or event["sequence"] != index or event["previous_event_digest"] != previous
                or event["stage"] not in STAGES or event["status"] not in STATUSES
            ):
                raise JournalError("AUDIT_CHAIN_ERROR", "Audit event chain is invalid", "events[%d]" % (index - 1))
            previous = event["record_digest"]
        if not audit["events"] or state["event_count"] != len(audit["events"]) or state["event_tip"] != previous:
            raise JournalError("AUDIT_CHAIN_ERROR", "State is not bound to the audit tip")
        final_event = audit["events"][-1]
        if final_event["stage"] != state["stage"] or final_event["status"] != state["status"]:
            raise JournalError("AUDIT_CHAIN_ERROR", "State and final audit event differ")

        mission = _load_json(self.artifacts / "mission.json")
        case_file = _load_json(self.artifacts / "case_file.json")
        expected_bindings = {"mission_digest": digest(mission), "case_digest": digest(case_file)}
        intake_names = {"intake_request.json", "intake_result.json"}
        actual_names = {path.name for path in actual_artifacts}
        present_intake_names = intake_names & actual_names
        if present_intake_names and present_intake_names != intake_names:
            raise JournalError("INTAKE_BINDING_ERROR", "Natural-language intake artifacts are incomplete")
        if present_intake_names:
            intake_request = _load_json(self.artifacts / "intake_request.json")
            intake_result = _load_json(self.artifacts / "intake_result.json")
            _validate_intake_binding(intake_request, intake_result, mission, case_file)
            expected_bindings.update({
                "intake_request_digest": digest(intake_request),
                "intake_result_digest": digest(intake_result),
            })
        if state["bindings"] != expected_bindings:
            raise JournalError("INPUT_BINDING_ERROR", "Mission or case binding changed")
        required_artifacts = {
            "MISSION_ACCEPTED": {"mission.json", "case_file.json"},
            "PLAN_READY": {"mission.json", "case_file.json", "planner_result.json"},
            "PLANNER_STOPPED": {"mission.json", "case_file.json", "planner_result.json"},
            "HIVE_COMPLETED": {"mission.json", "case_file.json", "planner_result.json", "hive_result.json"},
            "GOVERNANCE_COMPLETED": {
                "mission.json", "case_file.json", "planner_result.json", "hive_result.json", "final_result.json",
            },
        }[state["stage"]]
        optional = set(present_intake_names)
        if state["stage"] in {
            "PLAN_READY", "HIVE_COMPLETED", "GOVERNANCE_COMPLETED"
        }:
            optional.add("human_approval.json")
        if not required_artifacts.issubset(actual_names) or actual_names - required_artifacts - optional:
            raise JournalError("STAGE_ARTIFACT_ERROR", "Persistent artifacts do not match recorded stage")
        if "human_approval.json" in actual_names:
            approval = _load_json(self.artifacts / "human_approval.json")
            approval_fields = {
                "schema_version", "decision", "reviewer_id", "rationale", "approved_at_utc", "plan_id",
            }
            planner = _load_json(self.artifacts / "planner_result.json")
            if (
                not isinstance(approval, dict) or set(approval) != approval_fields
                or approval.get("schema_version") != "0.1" or approval.get("decision") != "APPROVE"
                or approval.get("plan_id") != (planner.get("hive_plan") or {}).get("plan_id")
                or any(not isinstance(approval.get(field), str) or not approval[field].strip() for field in (
                    "reviewer_id", "rationale", "approved_at_utc",
                ))
            ):
                raise JournalError("HUMAN_APPROVAL_CONTRACT_ERROR", "Persisted human approval is invalid")
        return {
            "status": "PASS",
            "run_id": state["run_id"],
            "stage": state["stage"],
            "run_status": state["status"],
            "artifact_count": len(actual_artifacts),
            "event_count": len(audit["events"]),
            "event_tip": state["event_tip"],
            "event_type_counts": {
                event_type: sum(
                    event["event_type"] == event_type for event in audit["events"]
                )
                for event_type in sorted({event["event_type"] for event in audit["events"]})
            },
        }
