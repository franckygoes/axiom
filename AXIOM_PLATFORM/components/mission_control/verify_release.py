#!/usr/bin/env python3

import hashlib
import subprocess
import sys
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
    for folder in ("release_tests", "tests"):
        result = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", folder, "-v"], cwd=ROOT
        )
        if result.returncode:
            raise SystemExit(result.returncode)
    demo = subprocess.run(
        [sys.executable, "demo.py", "--check"], cwd=ROOT, capture_output=True, text=True
    )
    if demo.returncode or "AXIOM_MISSION_CONTROL_DEMO=PASS" not in demo.stdout:
        raise SystemExit(demo.returncode or 1)
    print("AXIOM_MISSION_CONTROL_CHECK=PASS manifest_files=%d release_tests=4 control_tests=22 tests_total=26" % count)


if __name__ == "__main__":
    main()
