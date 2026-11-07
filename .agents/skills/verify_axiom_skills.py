#!/usr/bin/env python3
"""Vérification locale sans dépendance des cinq Skills AXIOM."""

from __future__ import annotations

import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
EXPECTED = {
    "axiom-prompty": ("NEEDS_INPUT", "ne jamais produire `ALLOW`"),
    "axiom-elite": ("[AUDIT TRACE]", "ne jamais produire la validation indépendante"),
    "axiom-validation": ("CONTRACT_ERROR", "ne pas réécrire"),
    "axiom-scoring": ("somme exacte", "plafond au total"),
    "axiom-decision": ("politiques versionnées", "ne jamais publier"),
}


def frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"\A---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        raise ValueError("frontmatter absent ou mal formé")
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip().strip('"')
    return fields


def verify_skill(name: str, required_phrases: tuple[str, str]) -> list[str]:
    errors: list[str] = []
    folder = ROOT / name
    skill_path = folder / "SKILL.md"
    metadata_path = folder / "agents" / "openai.yaml"
    reference_path = folder / "references" / "contracts-and-evals.md"

    for path in (skill_path, metadata_path, reference_path):
        if not path.is_file():
            errors.append(f"{name}: fichier absent: {path.relative_to(ROOT)}")
    if errors:
        return errors

    skill = skill_path.read_text(encoding="utf-8")
    metadata = metadata_path.read_text(encoding="utf-8")
    reference = reference_path.read_text(encoding="utf-8")
    fields = frontmatter(skill)

    if fields.get("name") != name:
        errors.append(f"{name}: nom de frontmatter incorrect")
    if len(fields.get("description", "")) < 80:
        errors.append(f"{name}: description de sélection trop courte")
    if "TODO" in skill or "TODO" in metadata or "TODO" in reference:
        errors.append(f"{name}: marqueur TODO résiduel")
    if f"${name}" not in metadata:
        errors.append(f"{name}: default_prompt sans invocation explicite")
    if "allow_implicit_invocation: true" not in metadata:
        errors.append(f"{name}: invocation implicite non activée")
    if "/Users/" in skill or "/Users/" in metadata or "/Users/" in reference:
        errors.append(f"{name}: chemin utilisateur absolu non portable")
    combined = (skill + "\n" + reference).lower()
    for phrase in required_phrases:
        if phrase.lower() not in combined:
            errors.append(f"{name}: invariant absent: {phrase}")
    return errors


def main() -> int:
    errors: list[str] = []
    for name, phrases in EXPECTED.items():
        errors.extend(verify_skill(name, phrases))
    if errors:
        for error in errors:
            print(f"FAIL {error}")
        return 1
    print(f"AXIOM_SKILLS_CHECK=PASS skills={len(EXPECTED)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
