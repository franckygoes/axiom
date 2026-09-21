#!/usr/bin/env python3
"""Run deterministic Prompt Kernel scenarios."""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

from axiom_prompt_kernel import compile_prompt_contract


ROOT = Path(__file__).resolve().parent


def base() -> Dict[str, Any]:
    return json.loads((ROOT / "examples" / "minimal_pass.json").read_text(encoding="utf-8"))


def scenarios() -> List[Tuple[str, Dict[str, Any], str]]:
    minimal = base()

    adaptive = copy.deepcopy(minimal)
    adaptive["request_id"] = "DEMO-ADAPTIVE-001"
    adaptive["execution_context"].update(
        preferred_mode="ADAPTIVE",
        adaptive_justification="A bounded reordering improves readability.",
        requested_adaptation_level="A2",
    )

    limited = copy.deepcopy(minimal)
    limited["request_id"] = "DEMO-LIMITED-001"
    for factor in limited["risk_inputs"].values():
        factor["rating"] = 2
    limited["risk_inputs"]["consequence"]["rating"] = 3

    escalate = copy.deepcopy(minimal)
    escalate["request_id"] = "DEMO-ESCALATE-001"
    for factor in escalate["risk_inputs"].values():
        factor["rating"] = 3
    escalate["execution_context"].update(external_release=True, human_gate_available=True)

    blocked = copy.deepcopy(minimal)
    blocked["request_id"] = "DEMO-BLOCK-001"
    for factor in blocked["risk_inputs"].values():
        factor["rating"] = 5

    precision = copy.deepcopy(minimal)
    precision["request_id"] = "DEMO-PRECISION-001"
    precision["prompt_contract"]["uncertainties"] = [
        {"id": "U-001", "text": "The target recipient is unknown.", "blocking": True}
    ]

    return [
        ("minimal-pass", minimal, "PASS"),
        ("adaptive-pass", adaptive, "PASS"),
        ("pass-with-limits", limited, "PASS_WITH_LIMITS"),
        ("human-escalation", escalate, "ESCALATE"),
        ("critical-block", blocked, "BLOCK"),
        ("request-precision", precision, "ESCALATE"),
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run AXIOM Prompt Kernel scenarios")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    results = []
    for name, document, expected in scenarios():
        result = compile_prompt_contract(document)
        if result["status"] != expected:
            print("AXIOM_PROMPT_KERNEL_DEMO=FAIL scenario=%s expected=%s actual=%s" % (name, expected, result["status"]))
            return 1
        results.append(
            {
                "scenario": name,
                "status": result["status"],
                "mode": result["decision_policy"]["decision_mode"],
                "risk_score": result["risk_assessment"]["score"],
                "risk_band": result["risk_assessment"]["risk_band"],
                "adaptation": result["decision_policy"]["adaptation"]["applied_level"],
            }
        )
    if args.check:
        print("AXIOM_PROMPT_KERNEL_DEMO=PASS scenarios=%d" % len(results))
    else:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
