#!/usr/bin/env python3
"""Verify the AXIOM 1.3.0-dev.3 candidate without reading any acceptance file."""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import build_candidate_manifest_dev3
import verify_candidate


ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "MANIFEST_CANDIDATE_v1.3.0-dev.3_SHA256.txt"
CANDIDATE = ROOT / "release" / "AXIOM_SUITE_CANDIDATE_v1.3.0-dev.3.json"
PYTHON_MATRIX = ["3.10", "3.11", "3.12", "3.13", "3.14"]
VERSIONS = {"suite": "1.3.0-dev.3", "platform": "1.2.0-dev.3", "openai_boundary": "0.1.0"}
BLOCKED_AUTHORITY = {
    "strictly_local_contract_evaluation": "GO",
    "openai_provider_execution": "BLOCK",
    "network": "BLOCK",
    "publication": "BLOCK",
    "real_billing": "BLOCK",
    "external_action": "BLOCK",
}
BASE_CONSTRAINTS = {
    "api_key_present": False,
    "provider_sdk_dependency": False,
    "provider_calls_performed": 0,
    "synthetic_observations_only": True,
    "mcp_authorized": False,
    "tools_authorized": False,
    "background_execution_authorized": False,
}
BASE_PRIVATE_RELEASE = {
    "release": "AXIOM_SUITE_v1.3.0-dev.2",
    "commit": "ecf05fa16ef123f2a30c3ec6b57846b4acc02710",
    "status": "APPROVED_PRIVATE",
}
AUD_020_FILES = {
    "AXIOM_PLATFORM/components/governance_kernel/tests/test_chain_runtime.py":
        "26a3e518456bd30dc9b7552090a6067da91c123e731c63ada3fb285cf2283c30",
    "AXIOM_PLATFORM/components/governance_kernel/axiom_runtime/chain_runtime.py":
        "f963cba239be11000d4b696b584d94cf705922c4107b7367df1366c478ca0405",
}
AVASO_STATUS = "NON_PRODUCTION / NO_LIVE_BILLING"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_text(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8").strip()


def load_candidate() -> dict:
    document = json.loads(CANDIDATE.read_text(encoding="utf-8"))
    expected_fields = {
        "schema_version", "release", "status", "created_on", "approved_by",
        "base_private_release", "versions", "authority", "constraints",
        "avaso_status", "audit_closure", "verification",
    }
    if set(document) != expected_fields:
        raise AssertionError("Candidate decision fields are invalid")
    if (
        document["schema_version"] != "1.0"
        or document["release"] != "AXIOM_SUITE_v1.3.0-dev.3"
        or document["status"] != "REVIEW"
        or document["created_on"] != "2026-11-28"
        or document["approved_by"] is not None
    ):
        raise AssertionError("Candidate decision identity or status is invalid")
    if document["base_private_release"] != BASE_PRIVATE_RELEASE:
        raise AssertionError("Candidate base private release is invalid")
    if document["versions"] != VERSIONS:
        raise AssertionError("Candidate versions are invalid")
    if document["authority"] != dict(BLOCKED_AUTHORITY, private_release_adoption="REVIEW"):
        raise AssertionError("Candidate authority is invalid")
    if document["constraints"] != dict(BASE_CONSTRAINTS, human_approval_required_for_adoption=True):
        raise AssertionError("Candidate constraints are invalid")
    if document["avaso_status"] != AVASO_STATUS:
        raise AssertionError("Candidate AVASO status is invalid")
    if document["audit_closure"] != {
        "AUD-020": {"status": "CLOSABLE", "evidence_files": AUD_020_FILES},
        "AUD-023": {"status": "PARTIALLY_CLOSED"},
        "AUD-025": {"status": "OPEN"},
    }:
        raise AssertionError("Candidate audit closure is invalid")
    verification = document["verification"]
    if set(verification) != {
        "python_matrix", "expected_tests", "expected_platform_manifest_files",
        "expected_candidate_manifest_files", "candidate_manifest", "platform_manifest",
    }:
        raise AssertionError("Candidate verification fields are invalid")
    if (
        verification["python_matrix"] != PYTHON_MATRIX
        or verification["candidate_manifest"] != MANIFEST.name
        or verification["platform_manifest"] != "AXIOM_PLATFORM/MANIFEST_SHA256.txt"
        or verification["expected_candidate_manifest_files"]
        != len(build_candidate_manifest_dev3.FILES)
    ):
        raise AssertionError("Candidate verification declaration is invalid")
    return document


def verify_candidate_manifest() -> int:
    if not MANIFEST.is_file():
        raise AssertionError("Candidate dev.3 manifest missing")
    listed = []
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        expected, relative = line.split("  ", 1)
        normalized = relative[2:] if relative.startswith("./") else relative
        target = ROOT / normalized
        if not target.is_file() or digest(target) != expected:
            raise AssertionError("Candidate dev.3 manifest mismatch: %s" % relative)
        listed.append(normalized)
    if tuple(listed) != build_candidate_manifest_dev3.FILES:
        raise AssertionError("Candidate dev.3 manifest coverage mismatch")
    return len(listed)


def verify_static_declarations() -> None:
    if read_text("VERSION") != "1.2.0":
        raise AssertionError("Frozen suite version changed")
    if read_text("CANDIDATE_VERSION") != VERSIONS["suite"]:
        raise AssertionError("Candidate version invalid")
    if read_text("AXIOM_PLATFORM/VERSION") != VERSIONS["platform"]:
        raise AssertionError("Platform candidate version invalid")
    if read_text("AXIOM_PLATFORM/components/openai_boundary/VERSION") != VERSIONS["openai_boundary"]:
        raise AssertionError("OpenAI boundary version invalid")
    registry = json.loads(
        (ROOT / "governance" / "openai_platform_capability_registry.json").read_text(encoding="utf-8")
    )
    if registry["axiom_candidate"] != VERSIONS["suite"] or registry["model_retirement_dates"] != "NOT_VERIFIED":
        raise AssertionError("OpenAI registry is not bound to the dev.3 candidate")
    lineage = json.loads(
        (ROOT / "AXIOM_PLATFORM" / "lineage" / "SOURCE_LINEAGE.json").read_text(encoding="utf-8")
    )
    if lineage["platform"] != "AXIOM_PLATFORM_v%s" % VERSIONS["platform"]:
        raise AssertionError("Platform lineage version invalid")
    avaso = read_text("AXIOM_PLATFORM/components/avaso_billing/README.md")
    if "Statut : `%s`" % AVASO_STATUS not in avaso:
        raise AssertionError("AVASO status declaration missing")
    for relative, expected in AUD_020_FILES.items():
        if digest(ROOT / relative) != expected:
            raise AssertionError("AUD-020 tracked evidence changed: %s" % relative)


def check_python_minor() -> str:
    actual_minor = "%d.%d" % sys.version_info[:2]
    expected_minor = os.environ.get("AXIOM_EXPECTED_PYTHON_MINOR")
    if expected_minor and actual_minor != expected_minor:
        raise AssertionError("Python matrix job mismatch")
    if actual_minor not in PYTHON_MATRIX:
        raise AssertionError("Python version outside the declared matrix")
    return actual_minor


def verify() -> dict:
    """Run every candidate check and return the measured values."""
    actual_minor = check_python_minor()
    verify_static_declarations()
    candidate = load_candidate()
    candidate_files = verify_candidate_manifest()
    platform_files, tests_total = verify_candidate.run_platform_verifier()
    verification = candidate["verification"]
    if platform_files != verification["expected_platform_manifest_files"]:
        raise AssertionError("Platform manifest count drift")
    if tests_total != verification["expected_tests"]:
        raise AssertionError("Candidate test count drift")
    return {
        "candidate": candidate,
        "candidate_files": candidate_files,
        "platform_files": platform_files,
        "tests_total": tests_total,
        "python": actual_minor,
    }


def main() -> None:
    result = verify()
    print(
        "AXIOM_CANDIDATE_CHECK=PASS candidate_version=%s candidate_files=%d "
        "platform_files=%d tests_total=%d python=%s status=VERIFIED_CANDIDATE "
        "decision=REVIEW provider_execution=BLOCK network=BLOCK external_actions=BLOCK"
        % (
            VERSIONS["suite"], result["candidate_files"], result["platform_files"],
            result["tests_total"], result["python"],
        )
    )


if __name__ == "__main__":
    main()
