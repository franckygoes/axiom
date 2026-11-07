#!/usr/bin/env python3
"""Construit le plugin privé AXIOM à partir des Skills canoniques."""

from __future__ import annotations

import argparse
import json
import shutil
import tempfile
import zipfile
from pathlib import Path


PLUGIN_DIR = Path(__file__).resolve().parent
REPO_ROOT = PLUGIN_DIR.parents[1]
SKILLS_ROOT = REPO_ROOT / ".agents" / "skills"
PLUGIN_NAME = "axiom-governance"
EXPECTED_SKILLS = (
    "axiom-prompty",
    "axiom-elite",
    "axiom-validation",
    "axiom-scoring",
    "axiom-decision",
)


def validate_manifest(manifest: dict[str, object]) -> str:
    if manifest.get("$schema") != "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json":
        raise ValueError("schéma plugin invalide")
    if manifest.get("name") != PLUGIN_NAME:
        raise ValueError("nom du plugin invalide")
    version = manifest.get("version")
    if not isinstance(version, str) or version.count(".") != 2:
        raise ValueError("version SemVer invalide")
    interface = manifest["extensions"]["com.openai"]["interface"]  # type: ignore[index]
    if len(interface["shortDescription"]) > 30:  # type: ignore[index]
        raise ValueError("shortDescription dépasse 30 caractères")
    if interface["category"] not in {  # type: ignore[index]
        "Business & Operations", "Communication", "Creativity",
        "Data & Analytics", "Developer Tools", "Education & Research",
        "Entertainment", "Finance", "Healthcare", "Other",
        "Productivity", "Scientific Research", "Security", "Travel",
    }:
        raise ValueError("catégorie non prise en charge")
    return version


def copy_skill(source: Path, destination: Path) -> None:
    if not (source / "SKILL.md").is_file():
        raise FileNotFoundError(f"Skill incomplet: {source.name}")
    shutil.copytree(
        source,
        destination,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"),
    )


def build(output: Path) -> Path:
    manifest = json.loads((PLUGIN_DIR / "plugin.json").read_text(encoding="utf-8"))
    version = validate_manifest(manifest)
    expected_name = f"{PLUGIN_NAME}-{version}.zip"
    if output.is_dir():
        output = output / expected_name
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="axiom-plugin-") as temporary:
        package = Path(temporary) / PLUGIN_NAME
        package.mkdir()
        shutil.copy2(PLUGIN_DIR / "plugin.json", package / "plugin.json")
        skills_destination = package / "skills"
        skills_destination.mkdir()
        for skill_name in EXPECTED_SKILLS:
            copy_skill(SKILLS_ROOT / skill_name, skills_destination / skill_name)

        if output.exists():
            output.unlink()
        with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(package.rglob("*")):
                if path.is_file():
                    archive.write(path, path.relative_to(package.parent))

    print(f"AXIOM_PLUGIN_BUILD=PASS archive={output} skills={len(EXPECTED_SKILLS)}")
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(tempfile.gettempdir()) / f"{PLUGIN_NAME}-1.0.0.zip",
    )
    args = parser.parse_args()
    build(args.output)


if __name__ == "__main__":
    main()
