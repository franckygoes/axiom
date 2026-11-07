#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from axiom_platform import (  # noqa: E402
    current_runtime_versions,
    recover_persistent_mission,
    resume_persistent_mission,
    start_persistent_mission,
)
from axiom_run_journal import JournalError, RunJournal  # noqa: E402


def load_json(path: str):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def emit(payload) -> None:
    print(json.dumps(payload, ensure_ascii=False, sort_keys=True), flush=True)


def parser() -> argparse.ArgumentParser:
    value = argparse.ArgumentParser(description="AXIOM persistence cross-process proof worker")
    value.add_argument("command", choices=("start", "resume", "inspect", "crash", "recover"))
    value.add_argument("--run-directory", required=True)
    value.add_argument("--key-file", required=True)
    value.add_argument("--mission")
    value.add_argument("--case-file")
    value.add_argument("--checkpoint", choices=("PLAN_READY", "HIVE_COMPLETED"))
    value.add_argument("--expected-stage", choices=("PLAN_READY", "HIVE_COMPLETED"))
    value.add_argument("--expected-event-tip")
    value.add_argument("--termination-confirmed", action="store_true")
    return value


def main(argv=None) -> int:
    arguments = parser().parse_args(argv)
    run_directory = Path(arguments.run_directory)
    key = Path(arguments.key_file).read_bytes()
    try:
        if arguments.command in {"start", "crash"}:
            if not arguments.mission or not arguments.case_file or not arguments.checkpoint:
                raise ValueError("start and crash require mission, case-file and checkpoint")
            mission = load_json(arguments.mission)
            case_file = load_json(arguments.case_file)
            if arguments.command == "crash":
                def abrupt_exit(*_args, **_kwargs):
                    os._exit(91)

                with patch.object(RunJournal, "interrupt", abrupt_exit):
                    start_persistent_mission(
                        mission, case_file, run_directory, key,
                        stop_after=arguments.checkpoint,
                    )
                return 91
            result = start_persistent_mission(
                mission, case_file, run_directory, key,
                stop_after=arguments.checkpoint,
            )
        elif arguments.command == "resume":
            result = resume_persistent_mission(run_directory, key)
        elif arguments.command == "recover":
            if not arguments.expected_stage or not arguments.expected_event_tip:
                raise ValueError("recover requires expected-stage and expected-event-tip")
            result = recover_persistent_mission(
                run_directory,
                key,
                arguments.expected_stage,
                arguments.expected_event_tip,
                termination_confirmed=arguments.termination_confirmed,
            )
        else:
            journal = RunJournal.load(
                run_directory,
                key,
                expected_platform_version=(ROOT / "VERSION").read_text(encoding="utf-8").strip(),
                expected_component_versions=current_runtime_versions(),
            )
            result = {
                "state": journal.state(),
                "verification": journal.verify(
                    expected_platform_version=(ROOT / "VERSION").read_text(encoding="utf-8").strip(),
                    expected_component_versions=current_runtime_versions(),
                ),
            }
        emit({"status": "PASS", "process_id": os.getpid(), "result": result})
        return 0
    except JournalError as error:
        emit({
            "status": "BLOCKED",
            "process_id": os.getpid(),
            "error": {"code": error.code, "message": str(error)},
        })
        return 2
    except (OSError, ValueError, json.JSONDecodeError) as error:
        emit({
            "status": "ERROR",
            "process_id": os.getpid(),
            "error": {"code": "WORKER_INPUT_ERROR", "message": str(error)},
        })
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
