#!/usr/bin/env python3
"""Regenerate the deterministic SHA-256 manifest for AXIOM Governance Kernel."""

from __future__ import annotations

import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "MANIFEST_SHA256.txt"
EXCLUDED_NAMES = {"MANIFEST_SHA256.txt", ".DS_Store"}


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def included_files() -> list[Path]:
    files = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.name in EXCLUDED_NAMES:
            continue
        if "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        files.append(path)
    return sorted(files, key=lambda path: path.relative_to(ROOT).as_posix())


def main() -> None:
    lines = [f"{digest(path)}  ./{path.relative_to(ROOT).as_posix()}" for path in included_files()]
    temporary = ROOT / ".manifest.tmp"
    temporary.write_text("\n".join(lines) + "\n", encoding="utf-8")
    temporary.replace(MANIFEST)
    print(f"AXIOM_MANIFEST_BUILT files={len(lines)}")


if __name__ == "__main__":
    main()
