"""Executable cross-process persistence and recovery proofs for AXIOM v1.1."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict

from axiom_run_journal import JournalError, RunJournal

from .runtime import current_runtime_versions


ROOT = Path(__file__).resolve().parents[1]
WORKER = ROOT / "examples" / "persistence_recovery" / "worker.py"
MISSION = ROOT / "components" / "prompty_planner" / "examples" / "mission_fictional_crisis.json"
CASE_FILE = ROOT / "components" / "ruche" / "examples" / "fictional_crisis_case.json"
PLATFORM_VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
KEY = b"axiom-persistence-resilience-proof-key-0001"
WRONG_KEY = b"axiom-persistence-resilience-wrong-key-0002"


class PersistenceProofError(RuntimeError):
    """Raised when an executable resilience proof does not meet its contract."""


def _digest(value: Any) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def _worker(
    command: str,
    run_directory: Path,
    key_file: Path,
    *extra: str,
    expected_exit: int = 0,
) -> Dict[str, Any]:
    completed = subprocess.run(
        [
            sys.executable,
            str(WORKER),
            command,
            "--run-directory",
            str(run_directory),
            "--key-file",
            str(key_file),
            *extra,
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env={"PYTHONDONTWRITEBYTECODE": "1"},
    )
    if completed.returncode != expected_exit:
        raise PersistenceProofError(
            "Worker %s exited %d instead of %d: %s"
            % (command, completed.returncode, expected_exit, completed.stderr.strip())
        )
    if expected_exit == 91:
        if completed.stdout.strip():
            raise PersistenceProofError("Abrupt worker unexpectedly emitted a result")
        return {"status": "ABRUPT_EXIT", "exit_code": 91}
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise PersistenceProofError("Worker did not emit valid JSON") from error
    return payload


def _start_arguments(checkpoint: str) -> tuple[str, ...]:
    return (
        "--mission", str(MISSION),
        "--case-file", str(CASE_FILE),
        "--checkpoint", checkpoint,
    )


def _final_summary(payload: Dict[str, Any]) -> Dict[str, Any]:
    result = payload["result"]
    integrity = result["result"]["integrity"]
    replay = integrity["replay_verification"]
    return {
        "final_status": result["status"],
        "final_stage": result["stage"],
        "governance_decision": result["result"]["governance"]["decision"],
        "plan_event_count": replay["plan_event_count"],
        "hive_event_count": replay["hive_event_count"],
        "resume_event_count": replay["resume_event_count"],
        "no_completed_stage_reexecution": replay["no_completed_stage_reexecution"],
        "resumed_without_agent_reexecution": integrity["resumed_without_agent_reexecution"],
        "planner_artifact_digest": replay["planner_artifact_digest"],
        "hive_artifact_digest": replay["hive_artifact_digest"],
    }


def _controlled_resume(checkpoint: str) -> Dict[str, Any]:
    with tempfile.TemporaryDirectory() as holder:
        root = Path(holder)
        key_file = root / "key.bin"
        key_file.write_bytes(KEY)
        run_directory = root / "run"
        started = _worker(
            "start", run_directory, key_file, *_start_arguments(checkpoint)
        )
        resumed = _worker("resume", run_directory, key_file)
        summary = _final_summary(resumed)
        checks = {
            "separate_process": started["process_id"] != resumed["process_id"],
            "checkpoint_interrupted": (
                started["result"]["stage"] == checkpoint
                and started["result"]["status"] == "INTERRUPTED"
            ),
            "completed": summary["final_stage"] == "GOVERNANCE_COMPLETED",
            "no_reexecution": (
                summary["plan_event_count"] == 1
                and summary["hive_event_count"] == 1
                and summary["no_completed_stage_reexecution"] is True
                and summary["resumed_without_agent_reexecution"] is True
            ),
        }
        return {
            "scenario": "CONTROLLED_RESUME_%s" % checkpoint,
            "checks": checks,
            "observed": summary,
            "status": "PASS" if all(checks.values()) else "FAIL",
        }


def _abrupt_recovery(checkpoint: str) -> Dict[str, Any]:
    with tempfile.TemporaryDirectory() as holder:
        root = Path(holder)
        key_file = root / "key.bin"
        key_file.write_bytes(KEY)
        run_directory = root / "run"
        crash = _worker(
            "crash", run_directory, key_file, *_start_arguments(checkpoint), expected_exit=91
        )
        inspected = _worker("inspect", run_directory, key_file)
        state = inspected["result"]["state"]
        recovered = _worker(
            "recover",
            run_directory,
            key_file,
            "--expected-stage",
            state["stage"],
            "--expected-event-tip",
            state["event_tip"],
            "--termination-confirmed",
        )
        summary = _final_summary(recovered)
        counts = recovered["result"]["journal_verification"]["event_type_counts"]
        checks = {
            "abrupt_exit": crash["exit_code"] == 91,
            "durable_active_checkpoint": (
                state["stage"] == checkpoint and state["status"] == "ACTIVE"
            ),
            "separate_recovery_process": inspected["process_id"] != recovered["process_id"],
            "recovery_audited": (
                counts.get("RUN_INTERRUPTED") == 1 and counts.get("RUN_RESUMED") == 1
            ),
            "no_reexecution": (
                summary["plan_event_count"] == 1
                and summary["hive_event_count"] == 1
                and summary["no_completed_stage_reexecution"] is True
                and summary["resumed_without_agent_reexecution"] is True
            ),
        }
        return {
            "scenario": "ABRUPT_RECOVERY_%s" % checkpoint,
            "checks": checks,
            "observed": summary,
            "status": "PASS" if all(checks.values()) else "FAIL",
        }


def _blocked_resume(kind: str) -> Dict[str, Any]:
    with tempfile.TemporaryDirectory() as holder:
        root = Path(holder)
        key_file = root / "key.bin"
        wrong_key_file = root / "wrong-key.bin"
        key_file.write_bytes(KEY)
        wrong_key_file.write_bytes(WRONG_KEY)
        run_directory = root / "run"
        _worker("start", run_directory, key_file, *_start_arguments("PLAN_READY"))
        expected = {
            "WRONG_KEY": "STATE_AUTH_ERROR",
            "ARTIFACT_TAMPER": "MANIFEST_COVERAGE_ERROR",
            "UNEXPECTED_FILE": "JOURNAL_STRUCTURE_ERROR",
        }[kind]
        selected_key = key_file
        if kind == "WRONG_KEY":
            selected_key = wrong_key_file
        elif kind == "ARTIFACT_TAMPER":
            path = run_directory / "artifacts" / "planner_result.json"
            document = json.loads(path.read_text(encoding="utf-8"))
            document["status"] = "TAMPERED"
            path.write_text(json.dumps(document), encoding="utf-8")
        else:
            (run_directory / "unexpected.txt").write_text("unexpected\n", encoding="utf-8")
        blocked = _worker("resume", run_directory, selected_key, expected_exit=2)
        checks = {
            "blocked": blocked["status"] == "BLOCKED",
            "expected_error": blocked["error"]["code"] == expected,
        }
        return {
            "scenario": kind,
            "checks": checks,
            "observed": {"error_code": blocked["error"]["code"]},
            "status": "PASS" if all(checks.values()) else "FAIL",
        }


def _version_drift() -> Dict[str, Any]:
    with tempfile.TemporaryDirectory() as holder:
        root = Path(holder)
        key_file = root / "key.bin"
        key_file.write_bytes(KEY)
        run_directory = root / "run"
        _worker("start", run_directory, key_file, *_start_arguments("PLAN_READY"))
        changed = dict(current_runtime_versions(), ruche="9.9.9")
        error_code = None
        try:
            RunJournal.load(
                run_directory,
                KEY,
                expected_platform_version=PLATFORM_VERSION,
                expected_component_versions=changed,
            )
        except JournalError as error:
            error_code = error.code
        checks = {"blocked": error_code == "VERSION_DRIFT"}
        return {
            "scenario": "VERSION_DRIFT",
            "checks": checks,
            "observed": {"error_code": error_code},
            "status": "PASS" if all(checks.values()) else "FAIL",
        }


def _recovery_binding() -> Dict[str, Any]:
    with tempfile.TemporaryDirectory() as holder:
        root = Path(holder)
        key_file = root / "key.bin"
        key_file.write_bytes(KEY)
        run_directory = root / "run"
        _worker(
            "crash", run_directory, key_file,
            *_start_arguments("PLAN_READY"), expected_exit=91,
        )
        blocked = _worker(
            "recover",
            run_directory,
            key_file,
            "--expected-stage",
            "PLAN_READY",
            "--expected-event-tip",
            "sha256:" + "0" * 64,
            "--termination-confirmed",
            expected_exit=2,
        )
        checks = {"blocked": blocked["error"]["code"] == "RECOVERY_BINDING_ERROR"}
        return {
            "scenario": "RECOVERY_BINDING",
            "checks": checks,
            "observed": {"error_code": blocked["error"]["code"]},
            "status": "PASS" if all(checks.values()) else "FAIL",
        }


def _recovery_confirmation() -> Dict[str, Any]:
    with tempfile.TemporaryDirectory() as holder:
        root = Path(holder)
        key_file = root / "key.bin"
        key_file.write_bytes(KEY)
        run_directory = root / "run"
        _worker(
            "crash", run_directory, key_file,
            *_start_arguments("PLAN_READY"), expected_exit=91,
        )
        inspected = _worker("inspect", run_directory, key_file)
        state = inspected["result"]["state"]
        blocked = _worker(
            "recover",
            run_directory,
            key_file,
            "--expected-stage",
            state["stage"],
            "--expected-event-tip",
            state["event_tip"],
            expected_exit=2,
        )
        checks = {"blocked": blocked["error"]["code"] == "RECOVERY_CONFIRMATION_ERROR"}
        return {
            "scenario": "RECOVERY_CONFIRMATION",
            "checks": checks,
            "observed": {"error_code": blocked["error"]["code"]},
            "status": "PASS" if all(checks.values()) else "FAIL",
        }


def run_persistence_resilience_proof_suite() -> Dict[str, Any]:
    """Run deterministic subprocess proofs for resume, abrupt recovery and refusal cases."""
    proofs = [
        _controlled_resume("PLAN_READY"),
        _controlled_resume("HIVE_COMPLETED"),
        _abrupt_recovery("PLAN_READY"),
        _abrupt_recovery("HIVE_COMPLETED"),
        _blocked_resume("WRONG_KEY"),
        _blocked_resume("ARTIFACT_TAMPER"),
        _blocked_resume("UNEXPECTED_FILE"),
        _version_drift(),
        _recovery_binding(),
        _recovery_confirmation(),
    ]
    payload = {
        "schema_version": "0.2",
        "proof_suite_id": "AXIOM_PERSISTENCE_RESILIENCE_PROOF_SUITE_V0_2",
        "platform_version": PLATFORM_VERSION,
        "scenario_count": len(proofs),
        "proofs": proofs,
        "status": "PASS" if all(proof["status"] == "PASS" for proof in proofs) else "FAIL",
    }
    return {**payload, "proof_suite_digest": _digest(payload)}
