#!/usr/bin/env python3

import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "MANIFEST_SHA256.txt"


def sha256(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


files = sorted(
    path for path in ROOT.rglob("*")
    if path.is_file()
    and path != MANIFEST
    and path.name != ".DS_Store"
    and "__pycache__" not in path.parts
    and path.suffix != ".pyc"
)
MANIFEST.write_text(
    "".join("%s  ./%s\n" % (sha256(path), path.relative_to(ROOT).as_posix()) for path in files),
    encoding="utf-8",
)
print("AXIOM_ELITE_MANIFEST_BUILT files=%d" % len(files))
