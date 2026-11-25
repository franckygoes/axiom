#!/usr/bin/env python3

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def verify_manifest() -> int:
    listed = set()
    for line in (ROOT / "MANIFEST_SHA256.txt").read_text(encoding="utf-8").splitlines():
        expected, relative = line.split("  ", 1)
        normalized = relative[2:] if relative.startswith("./") else relative
        target = ROOT / normalized
        if not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest() != expected:
            raise AssertionError("Manifest mismatch: %s" % relative)
        listed.add(normalized)
    actual = {
        path.relative_to(ROOT).as_posix()
        for path in ROOT.rglob("*")
        if path.is_file()
        and path.name not in {"MANIFEST_SHA256.txt", ".DS_Store"}
        and "__pycache__" not in path.parts
        and path.suffix != ".pyc"
    }
    if listed != actual:
        raise AssertionError("Manifest coverage mismatch")
    return len(listed)


def run_tests(folder: str) -> int:
    result = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", folder, "-v"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        sys.stderr.write(result.stdout)
        sys.stderr.write(result.stderr)
        raise SystemExit(result.returncode)
    match = re.search(r"Ran (\d+) tests? in", result.stdout + result.stderr)
    if match is None:
        raise AssertionError("unittest count missing: %s" % folder)
    return int(match.group(1))


def main() -> None:
    count = verify_manifest()
    json.loads((ROOT / "policies" / "openai_boundary_v0_1.json").read_text(encoding="utf-8"))
    json.loads((ROOT / "contracts" / "openai_observation.schema.json").read_text(encoding="utf-8"))
    tests_total = run_tests("release_tests") + run_tests("tests")
    print(
        "AXIOM_OPENAI_BOUNDARY_CHECK=PASS manifest_files=%d tests_total=%d "
        "provider_calls=0 network=BLOCK tools=BLOCK external_actions=BLOCK"
        % (count, tests_total)
    )


if __name__ == "__main__":
    main()
