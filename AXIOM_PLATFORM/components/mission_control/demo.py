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
        proof_bundle = service.export_proof_bundle(planned["run_id"])
        valid = (
            planned["stage"] == "PLAN_READY"
            and executed["stage"] == "HIVE_COMPLETED"
            and final["stage"] == "GOVERNANCE_COMPLETED"
            and final["integrity"] == "PASS"
            and final["human_approval"]["reviewer_id"] == "LOCAL-DEMO-REVIEWER"
            and final["final"]["governance_decision"] == "REVIEW"
            and len(final["agents"]) == 4
            and len(final["messages"]) == 5
            and final["anti_replay"]["resumed_without_agent_reexecution"] is True
            and proof_bundle["verification"]["status"] == "PASS"
            and proof_bundle["bundle_digest"].startswith("sha256:")
        )
    if arguments.check:
        print(
            "AXIOM_MISSION_CONTROL_DEMO=%s plan_gate=%s hive_gate=%s final=%s integrity=%s agents=%d messages=%d anti_replay=%s proof_export=%s"
            % (
                "PASS" if valid else "FAIL", planned["stage"], executed["stage"],
                final["stage"], final["integrity"], len(final["agents"]),
                len(final["messages"]),
                "PASS" if final["anti_replay"]["resumed_without_agent_reexecution"] else "FAIL",
                proof_bundle["verification"]["status"],
            )
        )
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
