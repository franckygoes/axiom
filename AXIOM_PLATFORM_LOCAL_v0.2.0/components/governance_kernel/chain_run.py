#!/usr/bin/env python3
"""Execute contract enforcement on a recorded AXIOM chain bundle."""

import argparse
import json
from pathlib import Path

from axiom_runtime.chain_runtime import execute_chain


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Validate an AXIOM five-stage evidence bundle")
    parser.add_argument("--bundle", type=Path, default=root / "data" / "chain_bundle_linkedin.json")
    parser.add_argument("--content-policy", type=Path, default=root / "data" / "linkedin_business_post_policy_v1.2.json")
    parser.add_argument("--governance-policy", type=Path, default=root / "data" / "governance_publication_v1.1.json")
    parser.add_argument("--governance-context", type=Path, default=root / "data" / "governance_context_linkedin.json")
    arguments = parser.parse_args()
    result = execute_chain(
        _load(arguments.bundle),
        _load(arguments.content_policy),
        _load(arguments.governance_policy),
        _load(arguments.governance_context),
    )
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    raise SystemExit(0 if result["runtime_status"] in {"SUCCESS", "STOPPED"} else 1)


if __name__ == "__main__":
    main()
