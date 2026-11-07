#!/usr/bin/env python3
"""Run and summarize one documented AXIOM v1.1 emblematic example."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLATFORM = ROOT / "AXIOM_PLATFORM"
if str(PLATFORM) not in sys.path:
    sys.path.insert(0, str(PLATFORM))

from axiom_platform import run_emblematic_proof_suite_v0_2  # noqa: E402


EXAMPLES = {
    "cyber": {
        "profile_id": "CYBER_CRISIS_SYNTHETIC_V0_1",
        "title": "Crise cyber défensive synthétique",
    },
    "trading": {
        "profile_id": "HISTORICAL_MARKET_ANALYSIS_V0_1",
        "title": "Analyse historique de trade ou turbo",
    },
    "osint": {
        "profile_id": "OSINT_CORPUS_AUDIT_V0_1",
        "title": "Audit OSINT sur corpus public fictif figé",
    },
}


def build_report(example: str) -> dict:
    suite = run_emblematic_proof_suite_v0_2()
    selected = EXAMPLES[example]
    proof = next(
        item for item in suite["proofs"]
        if item["profile_id"] == selected["profile_id"]
    )
    scenarios = proof["scenarios"]
    return {
        "example": example,
        "title": selected["title"],
        "platform_version": suite["platform_version"],
        "suite_status": suite["status"],
        "proof_status": proof["status"],
        "dossier_id": proof["dossier_id"],
        "dossier_digest": proof["dossier_digest"],
        "profile_id": proof["profile_id"],
        "mission_id": proof["mission_id"],
        "source_count": len(proof["source_digests"]),
        "scenario_checks": proof["scenario_checks"],
        "outcomes": {
            "NOMINAL": scenarios["NOMINAL"]["governance_decision"],
            "AMBIGUOUS": scenarios["AMBIGUOUS"]["planner_status"],
            "CONTRADICTION": scenarios["CONTRADICTION"]["governance_decision"],
            "TAMPER": scenarios["TAMPER"]["governance_decision"],
        },
        "nominal_message_chain_verified": scenarios["NOMINAL"][
            "message_chain_verified"
        ],
        "tamper_message_count": scenarios["TAMPER"]["message_count"],
        "proof_suite_digest": suite["proof_suite_digest"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Exécuter un exemple documenté AXIOM v1.1"
    )
    parser.add_argument("example", choices=tuple(EXAMPLES))
    args = parser.parse_args()
    report = build_report(args.example)
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if report["suite_status"] == report["proof_status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
