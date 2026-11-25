from __future__ import annotations

import copy
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict

from . import bootstrap  # noqa: F401
from .errors import MissionControlError

from axiom_platform import (  # noqa: E402
    available_mission_models,
    current_runtime_versions,
    intake_natural_language_mission,
    resume_persistent_mission,
    start_persistent_mission,
)
from axiom_run_journal import JournalError, RunJournal  # noqa: E402


PLATFORM_ROOT = Path(__file__).resolve().parents[3]
RUN_ID_PATTERN = re.compile(r"RUN-PERSIST-[0-9A-F]{16}")
ARTIFACTS = {
    "mission.json",
    "case_file.json",
    "planner_result.json",
    "human_approval.json",
    "hive_result.json",
    "final_result.json",
    "intake_request.json",
    "intake_result.json",
}


def _digest(value: Any) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


class MissionControlService:
    """Local application service over the exact persistent AXIOM runtime."""

    def __init__(
        self,
        storage_root: Path,
        journal_key: bytes,
        clock: Callable[[], str] | None = None,
    ) -> None:
        self.storage_root = Path(storage_root).resolve()
        self.journal_key = journal_key
        self.clock = clock or (
            lambda: datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        )
        self.storage_root.mkdir(parents=True, exist_ok=True)
        if not self.storage_root.is_dir():
            raise MissionControlError("STORAGE_ERROR", "Mission Control storage is not a directory", 500)

    def _platform_version(self) -> str:
        return (PLATFORM_ROOT / "VERSION").read_text(encoding="utf-8").strip()

    def _run_id(self, mission: Dict[str, Any], case_file: Dict[str, Any]) -> str:
        return "RUN-PERSIST-" + _digest({"mission": mission, "case_file": case_file}).split(":", 1)[1][:16].upper()

    def _directory(self, run_id: str) -> Path:
        if not isinstance(run_id, str) or RUN_ID_PATTERN.fullmatch(run_id) is None:
            raise MissionControlError("RUN_ID_ERROR", "Run identifier is invalid", 404)
        target = (self.storage_root / run_id).resolve()
        if target.parent != self.storage_root:
            raise MissionControlError("RUN_ID_ERROR", "Run path is invalid", 404)
        return target

    def _journal(self, run_id: str) -> RunJournal:
        try:
            return RunJournal.load(
                self._directory(run_id),
                self.journal_key,
                expected_platform_version=self._platform_version(),
                expected_component_versions=current_runtime_versions(),
            )
        except JournalError as error:
            raise MissionControlError(error.code, error.message, 409) from error

    def example(self) -> Dict[str, Any]:
        mission = json.loads((
            PLATFORM_ROOT / "components" / "prompty_planner" / "examples" / "mission_fictional_crisis.json"
        ).read_text(encoding="utf-8"))
        case_file = json.loads((
            PLATFORM_ROOT / "components" / "ruche" / "examples" / "fictional_crisis_case.json"
        ).read_text(encoding="utf-8"))
        return {"mission": mission, "case_file": case_file}

    def models(self) -> Dict[str, Any]:
        models = available_mission_models()
        return {"models": models, "count": len(models)}

    def intake(self, text: Any, model_id: Any) -> Dict[str, Any]:
        return intake_natural_language_mission(text, model_id)

    def start_text(self, text: Any, model_id: Any) -> Dict[str, Any]:
        intake_result = self.intake(text, model_id)
        if intake_result.get("status") != "READY":
            questions = "; ".join(intake_result.get("questions") or [])
            error = intake_result.get("error") or {}
            raise MissionControlError(
                error.get("code", "INTAKE_NOT_READY"),
                questions or error.get("message", "Natural-language intake is not ready"),
                422,
            )
        intake_request = {
            "schema_version": "0.1",
            "model_id": model_id,
            "text": text.strip(),
        }
        return self.start(
            intake_result["mission"],
            intake_result["case_file"],
            intake_request=intake_request,
            intake_result=intake_result,
        )

    def start(
        self,
        mission: Any,
        case_file: Any,
        intake_request: Any = None,
        intake_result: Any = None,
    ) -> Dict[str, Any]:
        if not isinstance(mission, dict) or not isinstance(case_file, dict):
            raise MissionControlError("INPUT_ERROR", "Mission and case_file must be JSON objects")
        run_id = self._run_id(mission, case_file)
        directory = self._directory(run_id)
        if directory.exists():
            raise MissionControlError("RUN_EXISTS", "This exact mission already exists", 409)
        try:
            start_persistent_mission(
                copy.deepcopy(mission),
                copy.deepcopy(case_file),
                directory,
                self.journal_key,
                stop_after="PLAN_READY",
                timestamp_utc=self.clock(),
                intake_request=copy.deepcopy(intake_request),
                intake_result=copy.deepcopy(intake_result),
            )
        except JournalError as error:
            raise MissionControlError(error.code, error.message, 409) from error
        return self.inspect(run_id)

    def list_runs(self) -> Dict[str, Any]:
        runs = []
        for path in sorted(self.storage_root.iterdir(), key=lambda item: item.name):
            if not path.is_dir() or RUN_ID_PATTERN.fullmatch(path.name) is None:
                continue
            try:
                runs.append(self.inspect(path.name, include_detail=False))
            except MissionControlError as error:
                runs.append({
                    "run_id": path.name,
                    "status": "INVALID",
                    "stage": "INTEGRITY_ERROR",
                    "error": error.to_dict(),
                })
        return {"runs": runs, "count": len(runs)}

    def inspect(self, run_id: str, include_detail: bool = True) -> Dict[str, Any]:
        journal = self._journal(run_id)
        state = journal.state()
        verification = journal.verify(self._platform_version(), current_runtime_versions())
        manifest = _load_json(journal.manifest_path)
        audit = _load_json(journal.audit_path)
        available = [
            name for name in sorted(ARTIFACTS)
            if (journal.artifacts / name).is_file()
        ]
        result: Dict[str, Any] = {
            "run_id": run_id,
            "status": state["status"],
            "stage": state["stage"],
            "event_count": state["event_count"],
            "artifact_count": verification["artifact_count"],
            "integrity": verification["status"],
            "available_artifacts": available,
            "actions": {
                "can_approve": state["status"] == "INTERRUPTED" and state["stage"] == "PLAN_READY",
                "can_resume": state["status"] == "INTERRUPTED" and state["stage"] == "HIVE_COMPLETED",
                "can_recover": state["status"] == "ACTIVE" and state["stage"] in {
                    "PLAN_READY", "HIVE_COMPLETED",
                },
            },
        }
        if not include_detail:
            return result
        mission = journal.read_artifact("mission.json")
        case_file = journal.read_artifact("case_file.json")
        signals = list(case_file.get("signals") or [])
        hypotheses = list(case_file.get("hypotheses") or [])
        result["dossier"] = {
            "mission_id": mission.get("mission_id"),
            "mission_profile": mission.get("mission_profile"),
            "case_id": mission.get("case_id"),
            "objective": mission.get("objective"),
            "constraints": copy.deepcopy(list(mission.get("constraints") or [])),
            "expected_evidence": copy.deepcopy(list(mission.get("expected_evidence") or [])),
            "signal_count": len(signals),
            "hypothesis_count": len(hypotheses),
            "source_ids": sorted({
                item.get("source_id") for item in signals
                if isinstance(item, dict) and isinstance(item.get("source_id"), str)
            }),
            "mission_digest": state["bindings"]["mission_digest"],
            "case_digest": state["bindings"]["case_digest"],
        }
        result["proofs"] = {
            "platform_version": state["platform_version"],
            "component_versions": copy.deepcopy(state["component_versions"]),
            "state_digest": state["record_digest"],
            "manifest_digest": manifest["record_digest"],
            "audit_digest": audit["record_digest"],
            "event_tip": state["event_tip"],
            "event_type_counts": copy.deepcopy(verification["event_type_counts"]),
            "artifacts": [
                {"name": entry["path"].split("/", 1)[1], "sha256": entry["sha256"]}
                for entry in manifest["entries"]
            ],
        }
        result["timeline"] = [
            {
                "sequence": event["sequence"],
                "event_type": event["event_type"],
                "stage": event["stage"],
                "status": event["status"],
                "timestamp_utc": event["timestamp_utc"],
                "event_digest": event["record_digest"],
                "previous_event_digest": event["previous_event_digest"],
                "payload": copy.deepcopy(event["payload"]),
            }
            for event in audit["events"]
        ]
        result["interruptions_and_recovery"] = [
            item for item in result["timeline"]
            if item["event_type"] in {"RUN_INTERRUPTED", "RUN_RESUMED"}
        ]
        counts = verification["event_type_counts"]
        result["anti_replay"] = {
            "plan_event_count": counts.get("PLAN_READY", 0),
            "hive_event_count": counts.get("HIVE_COMPLETED", 0),
            "resume_event_count": counts.get("RUN_RESUMED", 0),
            "no_completed_stage_reexecution": (
                counts.get("PLAN_READY", 0) <= 1 and counts.get("HIVE_COMPLETED", 0) <= 1
            ),
            "final_attestation_available": False,
            "resumed_without_agent_reexecution": None,
        }
        if "intake_result.json" in available:
            intake = journal.read_artifact("intake_result.json")
            result["intake"] = {
                "model_id": intake.get("model_id"),
                "status": intake.get("status"),
                "request_digest": intake.get("request_digest"),
                "normalization_digest": intake.get("normalization_digest"),
            }
        if "planner_result.json" in available:
            planner = journal.read_artifact("planner_result.json")
            result["planner"] = {
                "status": planner.get("status"),
                "elite_status": (planner.get("elite_assessment") or {}).get("status"),
                "questions": list((planner.get("elite_assessment") or {}).get("questions") or []),
                "plan_id": (planner.get("hive_plan") or {}).get("plan_id"),
                "agents": list(((planner.get("hive_plan") or {}).get("topology") or {}).get("agent_sequence") or []),
            }
        if "human_approval.json" in available:
            result["human_approval"] = journal.read_artifact("human_approval.json")
        if "hive_result.json" in available:
            hive = journal.read_artifact("hive_result.json")
            result["hive"] = {
                "status": hive.get("status"),
                "decision": (hive.get("final_briefing") or {}).get("decision"),
                "message_count": hive.get("message_count"),
                "message_chain_verified": hive.get("message_chain_verified"),
            }
            result["agents"] = [
                {
                    "agent_id": item.get("agent_id"),
                    "status": (item.get("agent_core_result") or {}).get("status"),
                    "execution_id": (item.get("agent_core_result") or {}).get("execution_id"),
                    "blueprint_digest": item.get("blueprint_digest"),
                    "input_message_id": item.get("input_message_id"),
                    "audit_chain_verified": (
                        ((item.get("agent_core_result") or {}).get("audit") or {}).get("chain_verified")
                    ),
                    "audit_event_count": (
                        ((item.get("agent_core_result") or {}).get("audit") or {}).get("event_count")
                    ),
                }
                for item in list(hive.get("agent_runs") or [])
            ]
            result["messages"] = [
                {
                    "sequence": message.get("sequence"),
                    "message_id": message.get("message_id"),
                    "message_type": message.get("message_type"),
                    "sender": message.get("sender"),
                    "recipient": message.get("recipient"),
                    "message_hash": message.get("message_hash"),
                    "previous_message_hash": message.get("previous_message_hash"),
                    "payload_digest": _digest(message.get("payload")),
                    "timestamp_utc": message.get("timestamp_utc"),
                }
                for message in list(hive.get("messages") or [])
            ]
        if "final_result.json" in available:
            final = journal.read_artifact("final_result.json")
            replay = ((final.get("integrity") or {}).get("replay_verification") or {})
            result["final"] = {
                "platform_status": final.get("status"),
                "governance_decision": (final.get("governance") or {}).get("decision"),
                "hive_plan_bound": (final.get("integrity") or {}).get("hive_plan_bound"),
            }
            result["anti_replay"] = {
                **copy.deepcopy(replay),
                "final_attestation_available": True,
                "resumed_without_agent_reexecution": (
                    (final.get("integrity") or {}).get("resumed_without_agent_reexecution")
                ),
            }
        return result

    def export_proof_bundle(self, run_id: str) -> Dict[str, Any]:
        """Return a self-contained local proof package after full journal verification."""
        journal = self._journal(run_id)
        verification = journal.verify(self._platform_version(), current_runtime_versions())
        state = journal.state()
        manifest = _load_json(journal.manifest_path)
        audit = _load_json(journal.audit_path)
        artifacts = {
            entry["path"].split("/", 1)[1]: journal.read_artifact(entry["path"].split("/", 1)[1])
            for entry in manifest["entries"]
        }
        bundle = {
            "schema_version": "0.2",
            "export_type": "AXIOM_LOCAL_VERIFIED_PROOF_BUNDLE",
            "exported_at_utc": self.clock(),
            "run_id": run_id,
            "verification": copy.deepcopy(verification),
            "state": state,
            "artifact_manifest": manifest,
            "audit_chain": audit,
            "artifacts": artifacts,
        }
        bundle["bundle_digest"] = _digest(bundle)
        return bundle

    def artifact(self, run_id: str, name: str) -> Any:
        if name not in ARTIFACTS:
            raise MissionControlError("ARTIFACT_ERROR", "Artifact name is not authorized", 404)
        journal = self._journal(run_id)
        if not (journal.artifacts / name).is_file():
            raise MissionControlError("ARTIFACT_NOT_FOUND", "Artifact is not available", 404)
        return journal.read_artifact(name)

    def approve(self, run_id: str, reviewer_id: Any, rationale: Any) -> Dict[str, Any]:
        if not isinstance(reviewer_id, str) or not reviewer_id.strip():
            raise MissionControlError("APPROVAL_ERROR", "Reviewer identifier is required")
        if not isinstance(rationale, str) or not rationale.strip():
            raise MissionControlError("APPROVAL_ERROR", "Approval rationale is required")
        journal = self._journal(run_id)
        state = journal.state()
        if state["stage"] != "PLAN_READY" or state["status"] != "INTERRUPTED":
            raise MissionControlError("APPROVAL_STAGE_ERROR", "Run is not awaiting plan approval", 409)
        planner = journal.read_artifact("planner_result.json")
        approval = {
            "schema_version": "0.1",
            "decision": "APPROVE",
            "reviewer_id": reviewer_id.strip(),
            "rationale": rationale.strip(),
            "approved_at_utc": self.clock(),
            "plan_id": planner["hive_plan"]["plan_id"],
        }
        try:
            journal.record_human_approval(approval, self.clock())
            resume_persistent_mission(
                self._directory(run_id), self.journal_key,
                stop_after="HIVE_COMPLETED", timestamp_utc=self.clock(),
            )
        except JournalError as error:
            raise MissionControlError(error.code, error.message, 409) from error
        return self.inspect(run_id)

    def resume(self, run_id: str) -> Dict[str, Any]:
        journal = self._journal(run_id)
        state = journal.state()
        if state["stage"] == "PLAN_READY":
            raise MissionControlError("HUMAN_APPROVAL_REQUIRED", "Plan approval is required before Ruche execution", 409)
        if state["stage"] != "HIVE_COMPLETED" or state["status"] != "INTERRUPTED":
            raise MissionControlError("RESUME_STAGE_ERROR", "Run is not awaiting final governance", 409)
        try:
            resume_persistent_mission(
                self._directory(run_id), self.journal_key, timestamp_utc=self.clock()
            )
        except JournalError as error:
            raise MissionControlError(error.code, error.message, 409) from error
        return self.inspect(run_id)

    def recover_checkpoint(
        self,
        run_id: str,
        expected_stage: Any,
        expected_event_tip: Any,
        termination_confirmed: Any,
    ) -> Dict[str, Any]:
        """Adopt an abrupt durable checkpoint without crossing the next human gate."""
        if termination_confirmed is not True:
            raise MissionControlError(
                "RECOVERY_CONFIRMATION_ERROR",
                "Recovery requires explicit confirmation that the original process ended",
            )
        journal = self._journal(run_id)
        state = journal.state()
        if state["status"] != "ACTIVE" or state["stage"] not in {"PLAN_READY", "HIVE_COMPLETED"}:
            raise MissionControlError(
                "RECOVERY_STATE_ERROR", "Run is not an active durable checkpoint", 409
            )
        if expected_stage != state["stage"] or expected_event_tip != state["event_tip"]:
            raise MissionControlError(
                "RECOVERY_BINDING_ERROR", "Recovery is not bound to the exact checkpoint", 409
            )
        try:
            journal.interrupt("ABRUPT_PROCESS_TERMINATION_CONFIRMED", self.clock())
        except JournalError as error:
            raise MissionControlError(error.code, error.message, 409) from error
        return self.inspect(run_id)
