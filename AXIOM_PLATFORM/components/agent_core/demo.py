#!/usr/bin/env python3
"""Run the governed, side-effect-free Agent Core demonstration."""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

from axiom_agent_core.audit import AuditJournal
from axiom_agent_core.engine import AgentCore
from axiom_agent_core.local_tools import build_local_registry


ROOT = Path(__file__).resolve().parent


def load(name: str):
    return json.loads((ROOT / "examples" / name).read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Run AXIOM Agent Core local demonstration")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as holder:
        audit_path = Path(holder) / "audit.jsonl"
        result = AgentCore(build_local_registry()).execute(
            load("prompt_kernel_packet.json"),
            load("local_note_blueprint.json"),
            load("local_note_plan.json"),
            audit_path=audit_path,
            clock=lambda: "2026-08-21T00:00:00Z",
        )
        events = [json.loads(line) for line in audit_path.read_text(encoding="utf-8").splitlines()]
    final_content = result["verified_steps"][-1]["output"]["content"] if result["verified_steps"] else ""
    valid = (
        result["status"] == "COMPLETED"
        and result["cycles_used"] == 2
        and len(result["verified_steps"]) == 2
        and result["audit"]["chain_verified"]
        and AuditJournal.verify(events)
        and "[SRC-001]" in final_content
        and "[SRC-002]" in final_content
    )
    if args.check:
        print(
            "AXIOM_AGENT_CORE_DEMO=%s cycles=%d verified_steps=%d audit_events=%d"
            % (
                "PASS" if valid else "FAIL",
                result["cycles_used"],
                len(result["verified_steps"]),
                result["audit"]["event_count"],
            )
        )
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
