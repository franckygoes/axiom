#!/usr/bin/env python3

import argparse
import tempfile
from pathlib import Path

from axiom_mission_control import MissionControlService


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as holder:
        service = MissionControlService(Path(holder), b"axiom-mission-control-demo-key-01")
        example = service.example()
        planned = service.start(example["mission"], example["case_file"])
        executed = service.approve(
            planned["run_id"], "LOCAL-DEMO-REVIEWER", "Exact bounded plan reviewed for local demo."
        )
        final = service.resume(planned["run_id"])
        valid = (
            planned["stage"] == "PLAN_READY"
            and executed["stage"] == "HIVE_COMPLETED"
            and final["stage"] == "GOVERNANCE_COMPLETED"
            and final["integrity"] == "PASS"
            and final["human_approval"]["reviewer_id"] == "LOCAL-DEMO-REVIEWER"
            and final["final"]["governance_decision"] == "REVIEW"
        )
    if arguments.check:
        print(
            "AXIOM_MISSION_CONTROL_DEMO=%s plan_gate=%s hive_gate=%s final=%s integrity=%s"
            % (
                "PASS" if valid else "FAIL", planned["stage"], executed["stage"],
                final["stage"], final["integrity"],
            )
        )
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
