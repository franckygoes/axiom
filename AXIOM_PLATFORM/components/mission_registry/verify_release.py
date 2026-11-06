#!/usr/bin/env python3
import hashlib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def verify_manifest():
    listed = set()
    for line in (ROOT / "MANIFEST_SHA256.txt").read_text(encoding="utf-8").splitlines():
        expected, relative = line.split("  ", 1)
        normalized = relative[2:] if relative.startswith("./") else relative
        target = ROOT / normalized
        if not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest() != expected:
            raise AssertionError("Manifest mismatch: %s" % relative)
        listed.add(normalized)
    actual = {path.relative_to(ROOT).as_posix() for path in ROOT.rglob("*") if path.is_file() and path.name not in {"MANIFEST_SHA256.txt", ".DS_Store"} and "__pycache__" not in path.parts and path.suffix != ".pyc"}
    if listed != actual:
        raise AssertionError("Manifest coverage mismatch")
    return len(listed)

def run(folder):
    result = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", folder, "-v"], cwd=ROOT, env={**os.environ, "PYTHONPATH": str(ROOT)})
    if result.returncode:
        raise SystemExit(result.returncode)

def main():
    count = verify_manifest()
    run("release_tests")
    run("tests")
    print("AXIOM_MISSION_REGISTRY_CHECK=PASS manifest_files=%d release_tests=4 registry_tests=8 tests_total=12" % count)

if __name__ == "__main__":
    main()
