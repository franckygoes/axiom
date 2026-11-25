#!/usr/bin/env python3

import hashlib
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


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
    tests_total = 0
    for folder in ("release_tests", "tests"):
        suite = unittest.defaultTestLoader.discover(str(ROOT / folder), top_level_dir=str(ROOT))
        tests_total += suite.countTestCases()
        if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
            raise SystemExit(1)
    print("AXIOM_RUN_JOURNAL_CHECK=PASS manifest_files=%d tests_total=%d" % (count, tests_total))


if __name__ == "__main__":
    main()
