"""Local command-line interface for AXIOM Agent Core."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .engine import AgentCore
from .errors import CoreError
from .local_tools import build_local_registry


EXIT_CODES = {"COMPLETED": 0, "ESCALATED": 2, "BLOCKED": 3, "INTERRUPTED": 5, "FAILED": 6}


def _load(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise CoreError("INPUT_READ_ERROR", str(error), str(path))
    except json.JSONDecodeError as error:
        raise CoreError("INVALID_JSON", error.msg, str(path), ["line=%d" % error.lineno])


def main(argv: Any = None) -> int:
    parser = argparse.ArgumentParser(description="Run a governed local AXIOM Agent Core plan")
    parser.add_argument("prompt_packet", type=Path)
    parser.add_argument("blueprint", type=Path)
    parser.add_argument("execution_plan", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--audit", type=Path)
    args = parser.parse_args(argv)
    try:
        packet = _load(args.prompt_packet)
        blueprint = _load(args.blueprint)
        plan = _load(args.execution_plan)
        result = AgentCore(build_local_registry()).execute(
            packet, blueprint, plan, audit_path=args.audit
        )
    except CoreError as error:
        result = {
            "schema_version": "0.1",
            "status": "BLOCKED",
            "reason": error.code,
            "error": error.to_dict(),
        }
    rendered = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return EXIT_CODES[result["status"]]
