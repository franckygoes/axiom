#!/usr/bin/env python3

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from axiom_platform import run_persistence_resilience_proof_suite  # noqa: E402


OUTPUT = Path(__file__).resolve().parent / "proofs_v0_2"


def main() -> None:
    result = run_persistence_resilience_proof_suite()
    if result["status"] != "PASS":
        raise SystemExit("Persistence resilience proof suite failed")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    proof = OUTPUT / "proof_suite.json"
    proof.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    checksum = hashlib.sha256(proof.read_bytes()).hexdigest()
    (OUTPUT / "MANIFEST_SHA256.txt").write_text(
        "%s  ./proof_suite.json\n" % checksum,
        encoding="utf-8",
    )
    print(
        "AXIOM_PERSISTENCE_PROOFS_V0_2=PASS scenarios=%d digest=%s"
        % (result["scenario_count"], result["proof_suite_digest"])
    )


if __name__ == "__main__":
    main()
