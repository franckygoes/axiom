#!/usr/bin/env python3
"""Verify the local candidate without changing the frozen v1.2.0 release."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "MANIFEST_CANDIDATE_SHA256.txt"
DECISION = ROOT / "release" / "AXIOM_SUITE_CANDIDATE_v1.3.0-dev.2.json"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_candidate_manifest() -> int:
    if not MANIFEST.is_file():
        raise AssertionError("Candidate manifest missing")
    count = 0
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        expected, relative = line.split("  ", 1)
        normalized = relative[2:] if relative.startswith("./") else relative
        target = ROOT / normalized
        if not target.is_file() or digest(target) != expected:
            raise AssertionError("Candidate manifest mismatch: %s" % relative)
        count += 1
    return count


def run_platform_verifier() -> tuple[int, int]:
    environment = dict(os.environ)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    result = subprocess.run(
        [sys.executable, "verify_release.py"],
        cwd=ROOT / "AXIOM_PLATFORM",
        env=environment,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        sys.stderr.write(result.stdout)
        sys.stderr.write(result.stderr)
        raise SystemExit(result.returncode)
    marker = re.search(
        r"AXIOM_PLATFORM_CHECK=PASS manifest_files=(\d+) tests_total=(\d+)",
        result.stdout,
    )
    if marker is None:
        raise AssertionError("Platform verification marker missing")
    return int(marker.group(1)), int(marker.group(2))


def main() -> None:
    if (ROOT / "VERSION").read_text(encoding="utf-8").strip() != "1.2.0":
        raise AssertionError("Frozen suite version changed")
    candidate_version = (ROOT / "CANDIDATE_VERSION").read_text(encoding="utf-8").strip()
    if candidate_version != "1.3.0-dev.2":
        raise AssertionError("Candidate version invalid")
    if (ROOT / "AXIOM_PLATFORM" / "VERSION").read_text(encoding="utf-8").strip() != "1.2.0-dev.2":
        raise AssertionError("Platform candidate version invalid")
    decision = json.loads(DECISION.read_text(encoding="utf-8"))
    if decision["status"] != "REVIEW" or decision["approved_by"] is not None:
        raise AssertionError("Candidate must remain unapproved")
    if decision["authority"] != {
        "strictly_local_contract_evaluation": "GO",
        "private_release_adoption": "REVIEW",
        "openai_provider_execution": "BLOCK",
        "network": "BLOCK",
        "publication": "BLOCK",
        "real_billing": "BLOCK",
        "external_action": "BLOCK",
    }:
        raise AssertionError("Candidate authority is invalid")
    expected_minor = os.environ.get("AXIOM_EXPECTED_PYTHON_MINOR")
    actual_minor = "%d.%d" % sys.version_info[:2]
    if expected_minor and actual_minor != expected_minor:
        raise AssertionError("Python matrix job mismatch")
    candidate_files = verify_candidate_manifest()
    platform_files, tests_total = run_platform_verifier()
    verification = decision["verification"]
    if candidate_files != verification["expected_candidate_manifest_files"]:
        raise AssertionError("Candidate manifest count drift")
    if platform_files != verification["expected_platform_manifest_files"]:
        raise AssertionError("Platform manifest count drift")
    if tests_total != verification["expected_tests"]:
        raise AssertionError("Candidate test count drift")
    print(
        "AXIOM_CANDIDATE_CHECK=PASS candidate_version=%s candidate_files=%d "
        "platform_files=%d tests_total=%d python=%s status=REVIEW "
        "provider_execution=BLOCK network=BLOCK external_actions=BLOCK"
        % (candidate_version, candidate_files, platform_files, tests_total, actual_minor)
    )


if __name__ == "__main__":
    main()
