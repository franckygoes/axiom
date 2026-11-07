#!/usr/bin/env python3

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from axiom_platform import run_emblematic_proof_suite_v0_2  # noqa: E402


OUTPUT = Path(__file__).resolve().parent / "proofs_v0_2"


def main() -> None:
    result = run_emblematic_proof_suite_v0_2()
    if result["status"] != "PASS":
        raise SystemExit("Emblematic v0.2 proof suite failed")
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
        "AXIOM_EMBLEMATIC_PROOFS_V0_2=PASS profiles=%d scenarios=%d digest=%s"
        % (result["profile_count"], result["scenario_count"], result["proof_suite_digest"])
    )


if __name__ == "__main__":
    main()
