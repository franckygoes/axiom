#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import unittest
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
    suite = unittest.defaultTestLoader.discover(str(ROOT / folder), top_level_dir=str(ROOT))
    count = suite.countTestCases()
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
    return count


def main() -> None:
    manifest_files = verify_manifest()
    for path in sorted((ROOT / "blueprints").glob("*.json")):
        json.loads(path.read_text(encoding="utf-8"))
    for path in sorted((ROOT / "policies").glob("*.json")):
        json.loads(path.read_text(encoding="utf-8"))
    release_tests = run_tests("release_tests")
    model_tests = run_tests("tests")
    print(
        "AXIOM_AVASO_BILLING_CHECK=PASS manifest_files=%d release_tests=%d "
        "model_tests=%d tests_total=%d"
        % (manifest_files, release_tests, model_tests, release_tests + model_tests)
    )


if __name__ == "__main__":
    main()
