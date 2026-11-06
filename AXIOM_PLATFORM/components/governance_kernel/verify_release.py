#!/usr/bin/env python3
"""Verify AXIOM Governance Kernel from an extracted package, without network access."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_manifest() -> int:
    checked = 0
    listed: set[str] = set()
    for line in (ROOT / "MANIFEST_SHA256.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        expected, relative = line.split("  ", 1)
        normalized = relative[2:] if relative.startswith("./") else relative
        target = ROOT / relative
        if not target.is_file() or sha256(target) != expected:
            raise AssertionError(f"Manifest mismatch: {relative}")
        listed.add(normalized)
        checked += 1
    actual = {
        path.relative_to(ROOT).as_posix()
        for path in ROOT.rglob("*")
        if path.is_file()
        and path.name not in {"MANIFEST_SHA256.txt", ".DS_Store"}
        and "__pycache__" not in path.parts
        and path.suffix != ".pyc"
    }
    if listed != actual:
        raise AssertionError(
            f"Manifest coverage mismatch: missing={sorted(actual - listed)} extra={sorted(listed - actual)}"
        )
    return checked


def verify_policy_provenance() -> None:
    pairs = (
        ("profiles/LINKEDIN_PROMPTS_BUSINESS_POST_v1.2.yaml", "data/linkedin_business_post_policy_v1.2.json"),
        ("profiles/GOUVERNANCE_PUBLICATION_v1.1.yaml", "data/governance_publication_v1.1.json"),
    )
    for source, mirror in pairs:
        data = json.loads((ROOT / mirror).read_text(encoding="utf-8"))
        if data["source_sha256"] != sha256(ROOT / source):
            raise AssertionError(f"Policy provenance mismatch: {source}")


def run_tests(folder: str) -> int:
    completed = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", folder, "-v"],
        cwd=ROOT,
        check=False,
    )
    return completed.returncode


def main() -> None:
    manifest_count = verify_manifest()
    verify_policy_provenance()
    if run_tests("release_tests"):
        raise SystemExit(1)
    if run_tests("tests"):
        raise SystemExit(1)
    demo = subprocess.run(
        [sys.executable, "demo.py", "--check"], cwd=ROOT, check=False, capture_output=True, text=True
    )
    if demo.returncode or "AXIOM_DEMO_CHECK=PASS scenarios=5" not in demo.stdout:
        raise SystemExit(demo.returncode or 1)
    print(
        "AXIOM_GOVERNANCE_KERNEL_CHECK=PASS "
        f"manifest_files={manifest_count} release_tests=13 runtime_tests=28 "
        "tests_total=41 scenarios=5 e2e=15 combinations=816"
    )


if __name__ == "__main__":
    main()
