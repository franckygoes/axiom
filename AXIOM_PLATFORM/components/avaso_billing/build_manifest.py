#!/usr/bin/env python3
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "MANIFEST_SHA256.txt"


def main() -> None:
    files = sorted(
        path for path in ROOT.rglob("*")
        if path.is_file()
        and path != MANIFEST
        and path.name != ".DS_Store"
        and "__pycache__" not in path.parts
        and path.suffix != ".pyc"
    )
    MANIFEST.write_text(
        "".join(
            "%s  ./%s\n" % (
                hashlib.sha256(path.read_bytes()).hexdigest(),
                path.relative_to(ROOT).as_posix(),
            )
            for path in files
        ),
        encoding="utf-8",
    )
    print("AXIOM_AVASO_BILLING_MANIFEST_BUILT files=%d" % len(files))


if __name__ == "__main__":
    main()
