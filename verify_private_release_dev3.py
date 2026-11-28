#!/usr/bin/env python3
"""Verify the private AXIOM 1.3.0-dev.3 release once a human has approved it.

Without the acceptance file this verifier stops in a controlled way: it prints
``AXIOM_PRIVATE_RELEASE_CHECK=NOT_APPROVED`` on stderr and exits with code 2.
Any violated assertion exits with code 1. It never prints PASS without an
acceptance that matches the candidate, its manifest, its commit and its logs.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import verify_candidate_dev3


ROOT = Path(__file__).resolve().parent
ACCEPTANCE_RELATIVE = "release/AXIOM_SUITE_ACCEPTANCE_v1.3.0-dev.3.json"
ACCEPTANCE = ROOT / ACCEPTANCE_RELATIVE
CANDIDATE_RELATIVE = "release/AXIOM_SUITE_CANDIDATE_v1.3.0-dev.3.json"
MANIFEST_RELATIVE = "MANIFEST_CANDIDATE_v1.3.0-dev.3_SHA256.txt"
EVIDENCE_DIRECTORY = "release/evidence/v1.3.0-dev.3"
CI_WORKFLOW = ROOT / ".github" / "workflows" / "ci.yml"
APPROVAL_STATEMENT = "Approuvé pour: `AXIOM 1.3.0-dev.3`"
DEV1_COMMIT = "64902f721492993b504e0e3a576a5e552f322e19"
DEV2_COMMIT = "ecf05fa16ef123f2a30c3ec6b57846b4acc02710"
FORBIDDEN_PATH_PATTERN = re.compile(r"/Users/|/Volumes/|/private/|/opt/|/tmp/|/home/|[A-Za-z]:\\Users\\")
NOT_APPROVED_EXIT = 2


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*arguments: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *arguments], cwd=ROOT, capture_output=True, text=True, check=False
    )


def load_acceptance() -> dict:
    document = json.loads(ACCEPTANCE.read_text(encoding="utf-8"))
    expected_fields = {
        "schema_version", "release", "status", "approved_on", "approved_by",
        "approval_statement", "attribution_assurance", "supersedes",
        "base_private_release", "versions", "authority", "constraints",
        "avaso_status", "audit_closure", "verification", "freeze", "evidence",
    }
    if set(document) != expected_fields:
        raise AssertionError("Private release acceptance fields are invalid")
    if (
        document["schema_version"] != "1.0"
        or document["release"] != "AXIOM_SUITE_v1.3.0-dev.3"
        or document["status"] != "APPROVED_PRIVATE"
        or document["approved_by"] != "APICULTEUR"
        or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(document["approved_on"]))
        or document["attribution_assurance"]
        != "DIRECT_HUMAN_DECLARATION_NOT_CRYPTOGRAPHICALLY_SIGNED"
    ):
        raise AssertionError("Private release approval identity is invalid")
    if document["approval_statement"] != APPROVAL_STATEMENT:
        raise AssertionError("Private release approval statement is not exact")
    return document


def verify_acceptance_against_candidate(acceptance: dict, candidate: dict) -> None:
    if acceptance["supersedes"] != {
        "artifact": CANDIDATE_RELATIVE,
        "sha256": digest(ROOT / CANDIDATE_RELATIVE),
        "previous_status": "REVIEW",
    }:
        raise AssertionError("Candidate decision lineage is invalid")
    for field in ("base_private_release", "versions", "avaso_status", "verification"):
        if acceptance[field] != candidate[field]:
            raise AssertionError("Acceptance diverges from candidate: %s" % field)
    if acceptance["authority"] != dict(candidate["authority"], private_release_adoption="GO"):
        raise AssertionError("Private release authority is invalid")
    expected_constraints = dict(candidate["constraints"])
    del expected_constraints["human_approval_required_for_adoption"]
    expected_constraints["human_approval_satisfied"] = True
    if acceptance["constraints"] != expected_constraints:
        raise AssertionError("Private release constraints are invalid")
    if acceptance["audit_closure"] != {
        "AUD-020": {
            "status": "CLOSED_REPRODUCIBLE",
            "evidence_files": candidate["audit_closure"]["AUD-020"]["evidence_files"],
        },
        "AUD-023": {"status": "PARTIALLY_CLOSED"},
        "AUD-025": {"status": "OPEN"},
    }:
        raise AssertionError("Private release audit closure is invalid")


def verify_freeze(acceptance: dict) -> str:
    freeze = acceptance["freeze"]
    if set(freeze) != {
        "logical_manifest_freeze", "candidate_commit", "candidate_manifest",
        "git_tag_created", "publication_performed",
    }:
        raise AssertionError("Private release freeze fields are invalid")
    commit = freeze["candidate_commit"]
    if (
        freeze["logical_manifest_freeze"] is not True
        or freeze["git_tag_created"] is not False
        or freeze["publication_performed"] is not False
        or not re.fullmatch(r"[0-9a-f]{40}", str(commit))
        or freeze["candidate_manifest"] != {
            "path": MANIFEST_RELATIVE,
            "sha256": digest(ROOT / MANIFEST_RELATIVE),
        }
    ):
        raise AssertionError("Private release freeze declaration is invalid")
    if git("merge-base", "--is-ancestor", commit, "HEAD").returncode != 0:
        raise AssertionError("Candidate commit is not an ancestor of HEAD")
    for relative in (CANDIDATE_RELATIVE, MANIFEST_RELATIVE):
        frozen = git("show", "%s:%s" % (commit, relative))
        if frozen.returncode != 0 or frozen.stdout != (ROOT / relative).read_text(encoding="utf-8"):
            raise AssertionError("Candidate artefact changed since the candidate commit: %s" % relative)
    return commit


def verify_evidence(acceptance: dict) -> int:
    entries = acceptance["evidence"]
    if not isinstance(entries, list) or not entries:
        raise AssertionError("Private release evidence is missing")
    listed = set()
    for entry in entries:
        if set(entry) != {"path", "sha256"}:
            raise AssertionError("Evidence entry fields are invalid")
        relative = entry["path"]
        if (
            not relative.startswith(EVIDENCE_DIRECTORY + "/")
            or ".." in Path(relative).parts
            or not relative.endswith(".log")
        ):
            raise AssertionError("Evidence path is invalid: %s" % relative)
        target = ROOT / relative
        if not target.is_file() or digest(target) != entry["sha256"]:
            raise AssertionError("Evidence mismatch: %s" % relative)
        if FORBIDDEN_PATH_PATTERN.search(target.read_text(encoding="utf-8")):
            raise AssertionError("Evidence contains an absolute or personal path: %s" % relative)
        listed.add(relative)
    actual = {
        path.relative_to(ROOT).as_posix()
        for path in (ROOT / EVIDENCE_DIRECTORY).rglob("*")
        if path.is_file() and path.name != ".DS_Store"
    }
    if listed != actual:
        raise AssertionError("Evidence coverage mismatch")
    return len(listed)


def ci_jobs() -> dict:
    text = CI_WORKFLOW.read_text(encoding="utf-8")
    jobs = {}
    for block in re.split(r"\n(?=  [A-Za-z0-9_-]+:\n)", text.split("\njobs:\n", 1)[1]):
        name = block.strip().split(":", 1)[0]
        jobs[name] = block
    return jobs


def verify_ci() -> None:
    jobs = ci_jobs()
    required = {"verify-private-dev1", "verify-private-dev2", "verify-private-dev3"}
    if not required.issubset(jobs):
        raise AssertionError("CI private release jobs are missing")
    dev1, dev2, dev3 = (jobs[name] for name in sorted(required))
    if "ref: %s" % DEV1_COMMIT not in dev1 or "verify_private_release.py" not in dev1:
        raise AssertionError("CI dev.1 job is not frozen on its commit")
    if "ref: %s" % DEV2_COMMIT not in dev2 or "verify_private_release.py" not in dev2:
        raise AssertionError("CI dev.2 job is not frozen on its commit")
    if (
        "ref:" in dev3
        or "fetch-depth: 0" not in dev3
        or "verify_candidate_dev3.py" not in dev3
        or "verify_private_release_dev3.py" not in dev3
    ):
        raise AssertionError("CI dev.3 job must follow HEAD and run both dev.3 verifiers")
    for block in (dev1, dev2, dev3):
        if '["3.10", "3.11", "3.12", "3.13", "3.14"]' not in block:
            raise AssertionError("CI Python matrix is incomplete")


def main() -> None:
    if not ACCEPTANCE.is_file():
        sys.stderr.write(
            "AXIOM_PRIVATE_RELEASE_CHECK=NOT_APPROVED release=1.3.0-dev.3 "
            "reason=ACCEPTANCE_MISSING\n"
        )
        raise SystemExit(NOT_APPROVED_EXIT)
    acceptance = load_acceptance()
    result = verify_candidate_dev3.verify()
    verify_acceptance_against_candidate(acceptance, result["candidate"])
    commit = verify_freeze(acceptance)
    evidence_files = verify_evidence(acceptance)
    verify_ci()
    print(
        "AXIOM_PRIVATE_RELEASE_CHECK=PASS release=1.3.0-dev.3 status=APPROVED_PRIVATE "
        "scope=LOCAL_ONLY candidate_commit=%s candidate_files=%d platform_files=%d "
        "tests_total=%d evidence_files=%d python=%s provider_execution=BLOCK network=BLOCK "
        "publication=BLOCK real_billing=BLOCK external_actions=BLOCK"
        % (
            commit, result["candidate_files"], result["platform_files"],
            result["tests_total"], evidence_files, result["python"],
        )
    )


if __name__ == "__main__":
    main()
