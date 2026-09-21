#!/usr/bin/env python3
"""Run deterministic AXIOM Governance Kernel demonstration scenarios."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from axiom_runtime import execute_runtime
from axiom_runtime.chain_runtime import execute_chain


ROOT = Path(__file__).resolve().parent
SCENARIOS = (
    "generic-allow",
    "generic-review",
    "generic-block",
    "chain-review",
    "chain-contract-error",
)
FIXED_TIMESTAMP = "2026-08-19T12:00:00Z"


def load_json(relative: str) -> dict[str, Any]:
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def run_scenario(name: str) -> dict[str, Any]:
    if name.startswith("generic-"):
        example = name.replace("generic-", "generic_")
        report = execute_runtime(
            ROOT / "examples" / f"{example}.json",
            ROOT / "data" / "policies.json",
            timestamp_utc=FIXED_TIMESTAMP,
        )
        return {
            "scenario": name,
            "runtime_status": report["runtime_status"],
            "decision": report["decision"],
            "risk_level": report["risk_level"],
            "human_review": report["human_review"],
        }

    bundle = load_json("data/chain_bundle_linkedin.json")
    content = load_json("data/linkedin_business_post_policy_v1.2.json")
    governance = load_json("data/governance_publication_v1.1.json")
    context = load_json("data/governance_context_linkedin.json")
    if name == "chain-review":
        result = execute_chain(
            bundle,
            content,
            governance,
            context,
            timestamp_utc=FIXED_TIMESTAMP,
        )
        payload = result["decision"]["payload"]
        return {
            "scenario": name,
            "runtime_status": result["runtime_status"],
            "content_decision": payload["content_decision"],
            "governance_decision": payload["governance_decision"],
            "publish_ready": payload["publish_ready"],
        }
    if name == "chain-contract-error":
        result = execute_chain(bundle, content, None, context, timestamp_utc=FIXED_TIMESTAMP)
        return {
            "scenario": name,
            "runtime_status": result["runtime_status"],
            "error_code": result["error"]["error_code"],
            "stage": result["error"]["stage"],
        }
    raise ValueError(f"Unknown scenario: {name}")


EXPECTED = {
    "generic-allow": {
        "scenario": "generic-allow",
        "runtime_status": "SUCCESS",
        "decision": "ALLOW",
        "risk_level": "LOW",
        "human_review": False,
    },
    "generic-review": {
        "scenario": "generic-review",
        "runtime_status": "SUCCESS",
        "decision": "REVIEW",
        "risk_level": "MEDIUM",
        "human_review": True,
    },
    "generic-block": {
        "scenario": "generic-block",
        "runtime_status": "SUCCESS",
        "decision": "BLOCK",
        "risk_level": "HIGH",
        "human_review": False,
    },
    "chain-review": {
        "scenario": "chain-review",
        "runtime_status": "SUCCESS",
        "content_decision": "ACCEPT",
        "governance_decision": "REVIEW",
        "publish_ready": False,
    },
    "chain-contract-error": {
        "scenario": "chain-contract-error",
        "runtime_status": "CONTRACT_ERROR",
        "error_code": "GOVERNANCE_POLICY_MISSING",
        "stage": "DECISION_ENGINE_BLUEPRINT",
    },
}


def check_all() -> list[dict[str, Any]]:
    results = [run_scenario(name) for name in SCENARIOS]
    mismatches = [result for result in results if result != EXPECTED[result["scenario"]]]
    if mismatches:
        raise AssertionError(json.dumps(mismatches, ensure_ascii=False, indent=2, sort_keys=True))
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Run AXIOM Governance Kernel deterministic examples")
    parser.add_argument("--scenario", choices=(*SCENARIOS, "all"), default="all")
    parser.add_argument("--check", action="store_true", help="Validate all scenarios against expected summaries")
    arguments = parser.parse_args()
    if arguments.check:
        check_all()
        print(f"AXIOM_DEMO_CHECK=PASS scenarios={len(SCENARIOS)}")
        return
    if arguments.scenario == "all":
        result: Any = [run_scenario(name) for name in SCENARIOS]
    else:
        result = run_scenario(arguments.scenario)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
