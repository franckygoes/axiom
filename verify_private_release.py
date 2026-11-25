#!/usr/bin/env python3
"""Verify the locally approved private AXIOM release and its bounded authority."""

from __future__ import annotations

import json
from pathlib import Path

import verify_candidate


ROOT = Path(__file__).resolve().parent
ACCEPTANCE = ROOT / "release" / "AXIOM_SUITE_ACCEPTANCE_v1.3.0-dev.1.json"


def load_acceptance() -> dict:
    document = json.loads(ACCEPTANCE.read_text(encoding="utf-8"))
    expected_fields = {
        "schema_version", "release", "status", "approved_on", "approved_by",
        "attribution_assurance", "supersedes_decision_id", "versions", "authority",
        "constraints", "verification", "freeze",
    }
    if set(document) != expected_fields:
        raise AssertionError("Private release acceptance fields are invalid")
    if document["release"] != "AXIOM_SUITE_v1.3.0-dev.1":
        raise AssertionError("Private release identifier is invalid")
    if document["status"] != "APPROVED_PRIVATE" or document["approved_by"] != "APICULTEUR":
        raise AssertionError("Private release approval is missing")
    if document["versions"] != {
        "suite": "1.3.0-dev.1",
        "platform": "1.2.0-dev.1",
        "historical_suite_baseline": "1.2.0",
    }:
        raise AssertionError("Private release versions are invalid")
    if document["authority"] != {
        "strictly_local_usage": "GO",
        "private_release_adoption": "GO",
        "publication": "BLOCK",
        "real_billing": "BLOCK",
        "external_action": "BLOCK",
    }:
        raise AssertionError("Private release authority is invalid")
    if document["constraints"] != {
        "local_only": True,
        "publication_authorized": False,
        "real_billing_authorized": False,
        "external_actions_authorized": False,
        "license_decided": False,
    }:
        raise AssertionError("Private release constraints are invalid")
    if document["freeze"] != {
        "logical_manifest_freeze": True,
        "git_commit_created": False,
        "git_tag_created": False,
        "publication_performed": False,
    }:
        raise AssertionError("Private release freeze declaration is invalid")
    return document


def main() -> None:
    acceptance = load_acceptance()
    if (ROOT / "VERSION").read_text(encoding="utf-8").strip() != "1.2.0":
        raise AssertionError("Historical suite baseline changed")
    if (ROOT / "CANDIDATE_VERSION").read_text(encoding="utf-8").strip() != "1.3.0-dev.1":
        raise AssertionError("Approved suite version changed")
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
        "AXIOM_PRIVATE_RELEASE_CHECK=PASS release=1.3.0-dev.1 status=APPROVED_PRIVATE "
        "scope=LOCAL_ONLY candidate_files=%d platform_files=%d tests_total=%d "
        "publication=BLOCK real_billing=BLOCK external_actions=BLOCK"
        % (candidate_files, platform_files, tests_total)
    )


if __name__ == "__main__":
    main()
