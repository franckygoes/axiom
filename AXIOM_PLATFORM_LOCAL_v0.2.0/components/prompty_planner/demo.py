#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json

from axiom_prompty import PromptyPlanner
from axiom_prompty.planner import ROOT


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description="AXIOM Prompty Planificateur local demo")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    mission = load(ROOT / "examples" / "mission_fictional_crisis.json")
    case_file = load(ROOT.parent / "ruche" / "examples" / "fictional_crisis_case.json")
    result = PromptyPlanner().plan(mission, case_file)
    plan = result.get("hive_plan") or {}
    valid = (
        result.get("status") == "READY"
        and (result.get("prompt_packet") or {}).get("status") == "PASS"
        and (result.get("agent_core") or {}).get("status") == "COMPLETED"
        and len(plan.get("agents", [])) == 4
        and plan.get("authorization", {}).get("status") == "READY"
    )
    if args.check:
        print(
            "AXIOM_PROMPTY_PLANNER_DEMO=%s status=%s prompt=%s agent_core=%s agents=%d"
            % (
                "PASS" if valid else "FAIL",
                result.get("status"),
                (result.get("prompt_packet") or {}).get("status"),
                (result.get("agent_core") or {}).get("status"),
                len(plan.get("agents", [])),
            )
        )
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
