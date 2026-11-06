#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def file_hash(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def verify_manifest():
    listed = set()
    for line in (ROOT / "MANIFEST_SHA256.txt").read_text(encoding="utf-8").splitlines():
        expected, relative = line.split("  ", 1)
        normalized = relative[2:] if relative.startswith("./") else relative
        target = ROOT / normalized
        if not target.is_file() or file_hash(target) != expected:
            raise AssertionError("Manifest mismatch: %s" % relative)
        listed.add(normalized)
    actual = {
        path.relative_to(ROOT).as_posix() for path in ROOT.rglob("*")
        if path.is_file() and path.name not in {"MANIFEST_SHA256.txt", ".DS_Store"}
        and "__pycache__" not in path.parts and path.suffix != ".pyc"
    }
    if listed != actual:
        raise AssertionError("Manifest coverage mismatch")
    return len(listed)


def main():
    count = verify_manifest()
    for relative in (
        "policies/planner_policy_v0_1.json", "blueprints/prompty_planner.json",
        "contracts/mission_contract.schema.json", "contracts/hive_plan.schema.json",
        "examples/mission_fictional_crisis.json", "examples/mission_needs_input.json",
    ):
        json.loads((ROOT / relative).read_text(encoding="utf-8"))
    for folder in ("release_tests", "tests"):
        result = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", folder, "-v"], cwd=ROOT)
        if result.returncode:
            raise SystemExit(result.returncode)
    demo = subprocess.run([sys.executable, "demo.py", "--check"], cwd=ROOT, capture_output=True, text=True)
    marker = "AXIOM_PROMPTY_PLANNER_DEMO=PASS status=READY prompt=PASS agent_core=COMPLETED agents=4"
    if demo.returncode or marker not in demo.stdout:
        raise SystemExit(demo.returncode or 1)
    print("AXIOM_PROMPTY_PLANNER_CHECK=PASS manifest_files=%d release_tests=6 planner_tests=27 tests_total=33" % count)


if __name__ == "__main__":
    main()
