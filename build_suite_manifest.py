#!/usr/bin/env python3
"""Construit le manifest de la couche AXIOM Suite v1.2.0."""

from __future__ import annotations

import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "MANIFEST_V1_2_SHA256.txt"
FIXED_FILES = {
    "VERSION",
    "README.md",
    "MANUEL_UTILISATION_AXIOM.md",
    "GPT_TO_SKILLS_MIGRATION.md",
    "WHITE_PAPER_AXIOM_v1.2.md",
    "AXIOM_SKILLS_FUNCTIONAL_ACCEPTANCE.md",
    "RELEASE_NOTES_v1.2.0.md",
    "build_suite_manifest.py",
    "verify_release.py",
    "release/AXIOM_SUITE_ACCEPTANCE_v1.2.0.json",
    "plugin/axiom-governance/plugin.json",
    "plugin/axiom-governance/README.md",
    "plugin/axiom-governance/build_plugin.py",
    "plugin/axiom-governance/verify_plugin.py",
    ".github/workflows/ci.yml",
    ".agents/skills/README.md",
    ".agents/skills/verify_axiom_skills.py",
}


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def files() -> list[Path]:
    paths = {ROOT / relative for relative in FIXED_FILES}
    for path in (ROOT / ".agents" / "skills").rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
            paths.add(path)
    missing = [path for path in paths if not path.is_file()]
    if missing:
        raise FileNotFoundError("Fichiers de release absents: " + ", ".join(str(p) for p in missing))
    return sorted(paths, key=lambda path: path.relative_to(ROOT).as_posix())


def main() -> None:
    selected = files()
    MANIFEST.write_text(
        "\n".join(
            f"{digest(path)}  ./{path.relative_to(ROOT).as_posix()}"
            for path in selected
        ) + "\n",
        encoding="utf-8",
    )
    print(f"AXIOM_SUITE_MANIFEST_BUILT files={len(selected)}")


if __name__ == "__main__":
    main()
