#!/usr/bin/env python3
"""Vérifie l'archive portable du plugin AXIOM sans dépendance tierce."""

from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path, PurePosixPath


PLUGIN_NAME = "axiom-governance"
EXPECTED_SKILLS = {
    "axiom-prompty",
    "axiom-elite",
    "axiom-validation",
    "axiom-scoring",
    "axiom-decision",
}


def verify(archive_path: Path) -> None:
    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
        if not names:
            raise AssertionError("archive vide")
        roots = {PurePosixPath(name).parts[0] for name in names}
        if roots != {PLUGIN_NAME}:
            raise AssertionError(f"racine d'archive invalide: {sorted(roots)}")
        if any(".." in PurePosixPath(name).parts for name in names):
            raise AssertionError("chemin traversant détecté")
        if any(name.endswith((".pyc", ".DS_Store")) or "__pycache__" in name for name in names):
            raise AssertionError("fichier parasite dans l'archive")

        manifest_path = f"{PLUGIN_NAME}/plugin.json"
        manifest = json.loads(archive.read(manifest_path).decode("utf-8"))
        if manifest["$schema"] != "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json":
            raise AssertionError("schéma absent")
        if manifest["name"] != PLUGIN_NAME or manifest["version"] != "1.0.0":
            raise AssertionError("identité ou version invalide")
        interface = manifest["extensions"]["com.openai"]["interface"]
        if len(interface["shortDescription"]) > 30:
            raise AssertionError("description courte trop longue")

        discovered: set[str] = set()
        for skill_name in EXPECTED_SKILLS:
            skill_path = f"{PLUGIN_NAME}/skills/{skill_name}/SKILL.md"
            text = archive.read(skill_path).decode("utf-8")
            match = re.match(r"\A---\n(.*?)\n---\n", text, re.DOTALL)
            if not match or f"name: {skill_name}" not in match.group(1):
                raise AssertionError(f"frontmatter invalide: {skill_name}")
            if "description:" not in match.group(1) or "TODO" in text:
                raise AssertionError(f"Skill incomplet: {skill_name}")
            discovered.add(skill_name)

        skill_files = {
            PurePosixPath(name).parts[2]
            for name in names
            if len(PurePosixPath(name).parts) == 4
            and PurePosixPath(name).parts[1] == "skills"
            and PurePosixPath(name).name == "SKILL.md"
        }
        if skill_files != discovered:
            raise AssertionError(f"Skills inattendus: {sorted(skill_files ^ discovered)}")

    print(f"AXIOM_PLUGIN_CHECK=PASS skills={len(EXPECTED_SKILLS)} archive={archive_path}")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: verify_plugin.py ARCHIVE.zip")
    verify(Path(sys.argv[1]).resolve())


if __name__ == "__main__":
    main()
