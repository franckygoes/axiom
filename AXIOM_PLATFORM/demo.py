#!/usr/bin/env python3

import argparse
import json
from pathlib import Path

from axiom_platform import execute_legacy_chain, run_planned_governed_hive


ROOT = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(description="AXIOM reconciled local platform demo")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    case_file = json.loads(
        (ROOT / "components" / "ruche" / "examples" / "fictional_crisis_case.json").read_text(encoding="utf-8")
    )
    mission = json.loads(
        (ROOT / "components" / "prompty_planner" / "examples" / "mission_fictional_crisis.json").read_text(encoding="utf-8")
    )
    legacy = execute_legacy_chain()
    governed_hive = run_planned_governed_hive(mission, case_file)
    legacy_payload = (legacy.get("decision") or {}).get("payload") or {}
    hive = governed_hive.get("hive") or {}
    governance = governed_hive.get("governance") or {}
    planner = governed_hive.get("prompty_planner") or {}
    valid = (
        legacy.get("runtime_status") == "SUCCESS"
        and legacy_payload.get("content_decision") == "ACCEPT"
        and legacy_payload.get("governance_decision") == "REVIEW"
        and governed_hive.get("status") == "PASS"
        and planner.get("status") == "READY"
        and (planner.get("prompt_packet") or {}).get("status") == "PASS"
        and (planner.get("agent_core") or {}).get("status") == "COMPLETED"
        and governed_hive.get("integrity", {}).get("hive_plan_bound") is True
        and hive.get("status") == "COMPLETED"
        and (hive.get("final_briefing") or {}).get("decision") == "REVIEW"
        and governance.get("decision") == "REVIEW"
    )
    if args.check:
        print(
            "AXIOM_PLATFORM_DEMO=%s legacy=%s legacy_content=%s legacy_governance=%s "
            "planner=%s prompt=%s planner_agent=%s hive=%s hive_plan_bound=%s "
            "hive_decision=%s governance=%s"
            % (
                "PASS" if valid else "FAIL",
                legacy.get("runtime_status"),
                legacy_payload.get("content_decision"),
                legacy_payload.get("governance_decision"),
                planner.get("status"),
                (planner.get("prompt_packet") or {}).get("status"),
                (planner.get("agent_core") or {}).get("status"),
                hive.get("status"),
                str(governed_hive.get("integrity", {}).get("hive_plan_bound")).lower(),
                (hive.get("final_briefing") or {}).get("decision"),
                governance.get("decision"),
            )
        )
    else:
        print(json.dumps({"legacy_chain": legacy, "governed_hive": governed_hive}, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
