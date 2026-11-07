#!/usr/bin/env python3

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent / "corpus_v0_2"
MANIFEST = ROOT / "MANIFEST_SHA256.txt"


def file_hash(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return "sha256:" + value.hexdigest()


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    index_path = ROOT / "index.json"
    index = load_json(index_path)
    for entry in index["dossiers"]:
        dossier_path = ROOT / entry["path"]
        dossier = load_json(dossier_path)
        for source in dossier["sources"]:
            source_path = dossier_path.parent / source["path"]
            source["sha256"] = file_hash(source_path)
        write_json(dossier_path, dossier)
        entry["sha256"] = file_hash(dossier_path)
    write_json(index_path, index)

    files = sorted(
        path for path in ROOT.rglob("*")
        if path.is_file() and path != MANIFEST and "__pycache__" not in path.parts
    )
    MANIFEST.write_text(
        "".join(
            "%s  ./%s\n" % (file_hash(path).split(":", 1)[1], path.relative_to(ROOT).as_posix())
            for path in files
        ),
        encoding="utf-8",
    )
    print("AXIOM_CORPUS_V0_2_BUILT dossiers=%d files=%d" % (len(index["dossiers"]), len(files)))


if __name__ == "__main__":
    main()
