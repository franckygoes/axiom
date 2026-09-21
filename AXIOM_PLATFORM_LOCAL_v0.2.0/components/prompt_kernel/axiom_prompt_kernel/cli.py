"""Command-line interface for AXIOM Prompt Kernel."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict

from .compiler import compile_prompt_contract
from .errors import ContractError


EXIT_CODES = {"PASS": 0, "PASS_WITH_LIMITS": 0, "ESCALATE": 2, "BLOCK": 3, "CONTRACT_ERROR": 4}


def _load(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise ContractError("INPUT_READ_ERROR", str(error), str(path))
    except json.JSONDecodeError as error:
        raise ContractError("INVALID_JSON", error.msg, str(path), ["line=%d" % error.lineno])


def main(argv: Any = None) -> int:
    parser = argparse.ArgumentParser(description="Compile an AXIOM Prompt Contract into Agent Core packets")
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        result: Dict[str, Any] = compile_prompt_contract(_load(args.input))
    except ContractError as error:
        result = error.to_dict()

    rendered = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return EXIT_CODES[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
