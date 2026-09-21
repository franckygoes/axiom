#!/usr/bin/env python3
"""Verify Agent Core package integrity and behavior locally."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Set


ROOT = Path(__file__).resolve().parent


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_manifest() -> int:
    listed: Set[str] = set()
    checked = 0
    for line in (ROOT / "MANIFEST_SHA256.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        expected, relative = line.split("  ", 1)
        normalized = relative[2:] if relative.startswith("./") else relative
        target = ROOT / relative
        if not target.is_file() or sha256(target) != expected:
            raise AssertionError("Manifest mismatch: %s" % relative)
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
            "Manifest coverage mismatch: missing=%s extra=%s"
            % (sorted(actual - listed), sorted(listed - actual))
        )
    return checked


def verify_structured_assets() -> None:
    for relative in (
        "policies/agent_core_policy_v0_1.json",
        "contracts/agent_blueprint.schema.json",
        "contracts/execution_plan.schema.json",
        "contracts/prompt_kernel_agent_packet.schema.json",
        "contracts/execution_result.schema.json",
        "examples/prompt_kernel_packet.json",
        "examples/local_note_blueprint.json",
        "examples/local_note_plan.json",
    ):
        json.loads((ROOT / relative).read_text(encoding="utf-8"))


def run_tests(folder: str) -> int:
    completed = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", folder, "-v"],
        cwd=ROOT,
        check=False,
    )
    return completed.returncode


def main() -> None:
    count = verify_manifest()
    verify_structured_assets()
    if run_tests("release_tests"):
        raise SystemExit(1)
    if run_tests("tests"):
        raise SystemExit(1)
    demo = subprocess.run(
        [sys.executable, "demo.py", "--check"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    marker = "AXIOM_AGENT_CORE_DEMO=PASS cycles=2 verified_steps=2 audit_events=15"
    if demo.returncode or marker not in demo.stdout:
        raise SystemExit(demo.returncode or 1)
    print(
        "AXIOM_AGENT_CORE_CHECK=PASS manifest_files=%d release_tests=10 core_tests=43 "
        "tests_total=53 scenarios=1 audit_events=15" % count
    )


if __name__ == "__main__":
    main()
