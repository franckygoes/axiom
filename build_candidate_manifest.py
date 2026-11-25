#!/usr/bin/env python3
"""Build the narrow manifest for the local AXIOM release candidate lineage."""

from __future__ import annotations

import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "MANIFEST_CANDIDATE_SHA256.txt"
FILES = (
    "CANDIDATE_VERSION",
    "build_candidate_manifest.py",
    "verify_candidate.py",
    "verify_private_release.py",
    "release/AXIOM_SUITE_CANDIDATE_v1.3.0-dev.2.json",
    "release/AXIOM_SUITE_ACCEPTANCE_v1.3.0-dev.2.json",
    "governance/CHATGPT_EVOLUTION_GOVERNANCE.md",
    "governance/chatgpt_capability_registry.json",
    "governance/openai_platform_capability_registry.json",
    "AXIOM_PLATFORM/MANIFEST_SHA256.txt",
    "AXIOM_PLATFORM/docs/CANDIDATE_STATUS_OPENAI_ALIGNMENT_2026-11-25.md",
    ".github/workflows/ci.yml",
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
    print("AXIOM_CANDIDATE_MANIFEST_BUILT files=%d" % len(FILES))


if __name__ == "__main__":
    main()
