#!/usr/bin/env python3
"""Build the candidate manifest for the private AXIOM 1.3.0-dev.3 lineage.

The manifest deliberately excludes the acceptance file and the CI workflow:
both change in the approval commit, which must leave this manifest valid.
"""

from __future__ import annotations

import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "MANIFEST_CANDIDATE_v1.3.0-dev.3_SHA256.txt"
FILES = (
    "CANDIDATE_VERSION",
    "build_candidate_manifest_dev3.py",
    "verify_candidate_dev3.py",
    "verify_private_release_dev3.py",
    "release/AXIOM_SUITE_CANDIDATE_v1.3.0-dev.3.json",
    "governance/CHATGPT_EVOLUTION_GOVERNANCE.md",
    "governance/chatgpt_capability_registry.json",
    "governance/openai_platform_capability_registry.json",
    "AXIOM_PLATFORM/MANIFEST_SHA256.txt",
    "AXIOM_PLATFORM/docs/CONSOLIDATION_DEV3_2026-11-28.md",
    "AXIOM_PLATFORM/docs/CLOSURE_MATRIX_AUD_2026-11-28.md",
    "AXIOM_PLATFORM/lineage/VERSION_MAP.md",
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    missing = [relative for relative in FILES if not (ROOT / relative).is_file()]
    if missing:
        raise AssertionError("Candidate manifest input missing: %s" % ", ".join(missing))
    MANIFEST.write_text(
        "".join("%s  ./%s\n" % (digest(ROOT / relative), relative) for relative in FILES),
        encoding="utf-8",
    )
    print("AXIOM_CANDIDATE_DEV3_MANIFEST_BUILT files=%d" % len(FILES))


if __name__ == "__main__":
    main()
