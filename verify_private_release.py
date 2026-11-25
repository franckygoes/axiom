#!/usr/bin/env python3
"""Verify the approved private AXIOM 1.3.0-dev.2 release and bounded authority."""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import verify_candidate


ROOT = Path(__file__).resolve().parent
ACCEPTANCE = ROOT / "release" / "AXIOM_SUITE_ACCEPTANCE_v1.3.0-dev.2.json"
CANDIDATE_DECISION = ROOT / "release" / "AXIOM_SUITE_CANDIDATE_v1.3.0-dev.2.json"


def load_acceptance() -> dict:
    document = json.loads(ACCEPTANCE.read_text(encoding="utf-8"))
    expected_fields = {
        "schema_version", "release", "status", "approved_on", "approved_by",
        "approval_statement", "attribution_assurance", "supersedes",
        "base_private_release", "versions", "authority", "constraints",
        "verification", "freeze",
    }
    if set(document) != expected_fields:
        raise AssertionError("Private release acceptance fields are invalid")
    if document["release"] != "AXIOM_SUITE_v1.3.0-dev.2":
        raise AssertionError("Private release identifier is invalid")
    if (
        document["schema_version"] != "1.0"
        or document["approved_on"] != "2026-11-25"
        or document["attribution_assurance"]
        != "DIRECT_HUMAN_DECLARATION_NOT_CRYPTOGRAPHICALLY_SIGNED"
        or document["base_private_release"] != {
            "release": "AXIOM_SUITE_v1.3.0-dev.1",
            "commit": "64902f7",
            "status": "APPROVED_PRIVATE",
        }
    ):
        raise AssertionError("Private release attribution or lineage is invalid")
    if (
        document["status"] != "APPROVED_PRIVATE"
        or document["approved_by"] != "APICULTEUR"
        or document["approval_statement"] != "Approuvé pour: `AXIOM 1.3.0-dev.2`"
    ):
        raise AssertionError("Private release approval is missing")
    if document["versions"] != {
        "suite": "1.3.0-dev.2",
        "platform": "1.2.0-dev.2",
        "openai_boundary": "0.1.0",
    }:
        raise AssertionError("Private release versions are invalid")
    if document["authority"] != {
        "strictly_local_contract_evaluation": "GO",
        "private_release_adoption": "GO",
        "openai_provider_execution": "BLOCK",
        "network": "BLOCK",
        "publication": "BLOCK",
        "real_billing": "BLOCK",
        "external_action": "BLOCK",
    }:
        raise AssertionError("Private release authority is invalid")
    if document["constraints"] != {
        "api_key_present": False,
        "provider_sdk_dependency": False,
        "provider_calls_performed": 0,
        "synthetic_observations_only": True,
        "mcp_authorized": False,
        "tools_authorized": False,
        "background_execution_authorized": False,
        "human_approval_satisfied": True,
    }:
        raise AssertionError("Private release constraints are invalid")
    if document["freeze"] != {
        "logical_manifest_freeze": True,
        "candidate_commit": "028efa9",
        "git_tag_created": False,
        "publication_performed": False,
    }:
        raise AssertionError("Private release freeze declaration is invalid")
    expected_candidate_digest = hashlib.sha256(CANDIDATE_DECISION.read_bytes()).hexdigest()
    if document["supersedes"] != {
        "artifact": "release/AXIOM_SUITE_CANDIDATE_v1.3.0-dev.2.json",
        "sha256": expected_candidate_digest,
        "previous_status": "REVIEW",
    }:
        raise AssertionError("Candidate decision lineage is invalid")
    return document


def main() -> None:
    acceptance = load_acceptance()
    if (ROOT / "VERSION").read_text(encoding="utf-8").strip() != "1.2.0":
        raise AssertionError("Historical suite baseline changed")
    if (ROOT / "CANDIDATE_VERSION").read_text(encoding="utf-8").strip() != "1.3.0-dev.2":
        raise AssertionError("Approved suite version changed")
    expected_minor = os.environ.get("AXIOM_EXPECTED_PYTHON_MINOR")
    actual_minor = "%d.%d" % sys.version_info[:2]
    if expected_minor and actual_minor != expected_minor:
        raise AssertionError("Python matrix job mismatch")
    candidate_files = verify_candidate.verify_candidate_manifest()
    platform_files, tests_total = verify_candidate.run_platform_verifier()
    verification = acceptance["verification"]
    if verification["python_matrix"] != ["3.10", "3.11", "3.12", "3.13", "3.14"]:
        raise AssertionError("Private release Python matrix is invalid")
    if tests_total != verification["expected_tests"]:
        raise AssertionError("Private release test count drift")
    if platform_files != verification["expected_platform_manifest_files"]:
        raise AssertionError("Private release platform manifest count drift")
    if candidate_files != verification["expected_candidate_manifest_files"]:
        raise AssertionError("Private release candidate manifest count drift")
    print(
        "AXIOM_PRIVATE_RELEASE_CHECK=PASS release=1.3.0-dev.2 status=APPROVED_PRIVATE "
        "scope=LOCAL_ONLY candidate_files=%d platform_files=%d tests_total=%d python=%s "
        "provider_execution=BLOCK network=BLOCK publication=BLOCK "
        "real_billing=BLOCK external_actions=BLOCK"
        % (candidate_files, platform_files, tests_total, actual_minor)
    )


if __name__ == "__main__":
    main()
