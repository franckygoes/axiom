#!/usr/bin/env python3

import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "MANIFEST_SHA256.txt"


def file_hash(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def files_to_record():
    return sorted(
        (
            path for path in ROOT.rglob("*")
            if path.is_file()
            and path != MANIFEST
            and path.name != ".DS_Store"
            and "__pycache__" not in path.parts
            and path.suffix != ".pyc"
        ),
        key=lambda path: path.relative_to(ROOT).as_posix(),
    )


def main():
    files = files_to_record()
    MANIFEST.write_text(
        "\n".join(
            "%s  ./%s" % (file_hash(path), path.relative_to(ROOT).as_posix())
            for path in files
        ) + "\n",
        encoding="utf-8",
    )
    print("AXIOM_PLATFORM_MANIFEST_BUILT files=%d" % len(files))


if __name__ == "__main__":
    main()
