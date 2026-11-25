#!/usr/bin/env python3

import hashlib
import os
import re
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


def marker_test_count(result, label):
    match = re.search(r"tests_total=(\d+)", result.stdout or "")
    if match is None:
        raise AssertionError("Test count marker missing: %s" % label)
    return int(match.group(1))


def unittest_test_count(result, label):
    output = (result.stdout or "") + "\n" + (result.stderr or "")
    match = re.search(r"Ran (\d+) tests? in", output)
    if match is None:
        raise AssertionError("unittest count missing: %s" % label)
    return int(match.group(1))


def main():
    count = verify_manifest()
    test_counts = {}
    for component in (
        "governance_kernel", "prompt_kernel", "agent_core", "elite_agent",
        "mission_registry", "prompty_planner", "run_journal", "mission_control",
        "avaso_billing", "openai_boundary",
    ):
        folder = ROOT / "components" / component
        result = run([sys.executable, "verify_release.py"], folder, capture=True)
        test_counts[component] = marker_test_count(result, component)
    ruche = ROOT / "components" / "ruche"
    result = run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
        ruche, ruche, capture=True,
    )
    test_counts["ruche"] = unittest_test_count(result, "ruche")
    stack = ROOT / "integrations" / "local_stack"
    result = run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
        stack, stack, capture=True,
    )
    test_counts["local_stack"] = unittest_test_count(result, "local_stack")
    for folder in ("tests", "release_tests"):
        result = run(
            [sys.executable, "-m", "unittest", "discover", "-s", folder, "-v"],
            ROOT, capture=True,
        )
        test_counts[folder] = unittest_test_count(result, folder)
    demo = run([sys.executable, "demo.py", "--check"], ROOT, capture=True)
    if "AXIOM_PLATFORM_DEMO=PASS" not in demo.stdout:
        raise SystemExit(1)
    print(
        "AXIOM_PLATFORM_CHECK=PASS manifest_files=%d tests_total=%d components=%s"
        % (
            count,
            sum(test_counts.values()),
            ",".join("%s:%d" % item for item in sorted(test_counts.items())),
        )
    )


if __name__ == "__main__":
    main()
