#!/usr/bin/env python3
"""Recette canonique de la suite privée AXIOM v1.2.0."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "MANIFEST_V1_2_SHA256.txt"
PLUGIN_ARCHIVE = Path(tempfile.gettempdir()) / "axiom-governance-1.0.0.zip"


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def verify_manifest() -> int:
    if not MANIFEST.is_file():
        raise AssertionError("Manifest v1.2 absent")
    count = 0
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        expected, relative = line.split("  ", 1)
        normalized = relative[2:] if relative.startswith("./") else relative
        target = ROOT / normalized
        if not target.is_file() or digest(target) != expected:
            raise AssertionError(f"Manifest mismatch: {relative}")
        count += 1
    return count


def run(command: list[str], cwd: Path = ROOT) -> str:
    environment = dict(os.environ)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    result = subprocess.run(
        command,
        cwd=cwd,
        env=environment,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        sys.stderr.write(result.stdout)
        sys.stderr.write(result.stderr)
        raise SystemExit(result.returncode)
    return result.stdout


def verify_acceptance() -> None:
    acceptance = json.loads(
        (ROOT / "release" / "AXIOM_SUITE_ACCEPTANCE_v1.2.0.json").read_text(encoding="utf-8")
    )
    assert acceptance["release"] == "AXIOM_SUITE_v1.2.0"
    assert acceptance["status"] == "APPROVED_PRIVATE"
    assert acceptance["publication"] == "NOT_AUTHORIZED"
    assert acceptance["license"] == "NOT_DECIDED"
    assert acceptance["components"]["platform_engine"]["tests"] == 406
    assert acceptance["components"]["skills"]["count"] == 5
    assert acceptance["components"]["canonical_plugin"]["discoverability"] == "PRIVATE"
    assert len(acceptance["components"]["migrated_gpts"]) == 5
    assert all(item["visibility"] == "PRIVATE" for item in acceptance["components"]["migrated_gpts"])
    assert not any(acceptance["external_actions"].values())


def main() -> None:
    if (ROOT / "VERSION").read_text(encoding="utf-8").strip() != "1.2.0":
        raise AssertionError("Version de suite invalide")
    manifest_files = verify_manifest()
    verify_acceptance()

    skill_output = run([sys.executable, ".agents/skills/verify_axiom_skills.py"])
    if "AXIOM_SKILLS_CHECK=PASS skills=5" not in skill_output:
        raise AssertionError("Recette Skills absente")

    build_output = run([sys.executable, "plugin/axiom-governance/build_plugin.py"])
    if "AXIOM_PLUGIN_BUILD=PASS" not in build_output:
        raise AssertionError("Construction plugin absente")
    plugin_output = run([
        sys.executable,
        "plugin/axiom-governance/verify_plugin.py",
        str(PLUGIN_ARCHIVE),
    ])
    if "AXIOM_PLUGIN_CHECK=PASS skills=5" not in plugin_output:
        raise AssertionError("Recette plugin absente")

    platform_output = run([sys.executable, "verify_release.py"], ROOT / "AXIOM_PLATFORM")
    if "AXIOM_PLATFORM_CHECK=PASS" not in platform_output or "tests_total=406" not in platform_output:
        raise AssertionError("Recette plateforme absente")

    print(
        "AXIOM_SUITE_CHECK=PASS suite_version=1.2.0 platform_version=1.1.0 "
        f"manifest_files={manifest_files} platform_tests=406 skills=5 plugin=PASS migrations=5"
    )


if __name__ == "__main__":
    main()
