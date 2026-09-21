#!/usr/bin/env python3
"""Build a complete SHA-256 manifest for the local Agent Core package."""

from __future__ import annotations

import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "MANIFEST_SHA256.txt"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def included(path: Path) -> bool:
    return (
        path.is_file()
        and path != MANIFEST
        and path.name != ".DS_Store"
        and "__pycache__" not in path.parts
        and path.suffix != ".pyc"
    )


def main() -> None:
    paths = sorted((path for path in ROOT.rglob("*") if included(path)), key=lambda item: item.relative_to(ROOT).as_posix())
    lines = ["%s  ./%s" % (sha256(path), path.relative_to(ROOT).as_posix()) for path in paths]
    MANIFEST.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("AXIOM_AGENT_CORE_MANIFEST_BUILT files=%d" % len(paths))


if __name__ == "__main__":
    main()
