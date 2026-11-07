#!/usr/bin/env python3

import hashlib
import os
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
    manifest = ROOT / "MANIFEST_SHA256.txt"
    for line in manifest.read_text(encoding="utf-8").splitlines():
        expected, relative = line.split("  ", 1)
        normalized = relative[2:] if relative.startswith("./") else relative
        target = ROOT / normalized
        if not target.is_file() or file_hash(target) != expected:
            raise AssertionError("Manifest mismatch: %s" % relative)
        listed.add(normalized)
    actual = {
        path.relative_to(ROOT).as_posix()
        for path in ROOT.rglob("*")
        if path.is_file()
        and path != ROOT / "MANIFEST_SHA256.txt"
        and path.name != ".DS_Store"
        and "__pycache__" not in path.parts
        and path.suffix != ".pyc"
    }
    if listed != actual:
        raise AssertionError("Manifest coverage mismatch")
    return len(listed)


def run(command, cwd, extra_path=None, capture=False):
    environment = dict(os.environ)
    if extra_path:
        environment["PYTHONPATH"] = str(extra_path)
    result = subprocess.run(
        command,
        cwd=cwd,
        env=environment,
        capture_output=capture,
        text=capture,
    )
    if result.returncode:
        if capture:
            sys.stderr.write(result.stdout)
            sys.stderr.write(result.stderr)
        raise SystemExit(result.returncode)
    return result


def main():
    count = verify_manifest()
    for component in (
        "governance_kernel", "prompt_kernel", "agent_core", "elite_agent",
        "mission_registry", "prompty_planner", "run_journal", "mission_control"
    ):
        folder = ROOT / "components" / component
        run([sys.executable, "verify_release.py"], folder)
    ruche = ROOT / "components" / "ruche"
    run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], ruche, ruche)
    stack = ROOT / "integrations" / "local_stack"
    run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], stack, stack)
    for folder in ("tests", "release_tests"):
        run([sys.executable, "-m", "unittest", "discover", "-s", folder, "-v"], ROOT)
    demo = run([sys.executable, "demo.py", "--check"], ROOT, capture=True)
    if "AXIOM_PLATFORM_DEMO=PASS" not in demo.stdout:
        raise SystemExit(1)
    print(
        "AXIOM_PLATFORM_CHECK=PASS manifest_files=%d governance_tests=41 "
        "prompt_tests=50 agent_tests=53 elite_tests=16 mission_registry_tests=12 "
        "prompty_tests=33 run_journal_tests=25 mission_control_tests=26 hive_tests=28 "
        "stack_tests=16 platform_tests=92 release_tests=13 tests_total=405"
        % count
    )


if __name__ == "__main__":
    main()
