#!/usr/bin/env python3
"""Command-line entry point for the complete offline validation runtime."""

import argparse
import json
from pathlib import Path

from axiom_runtime import execute_runtime


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Execute AXIOM Validation Runtime v1.0")
    root = Path(__file__).resolve().parent
    parser.add_argument("--input", type=Path, default=root / "data" / "input_task.json")
    parser.add_argument("--policies", type=Path, default=root / "data" / "policies.json")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--audit", type=Path)
    return parser


def main() -> None:
    arguments = build_argument_parser().parse_args()
    report = execute_runtime(
        arguments.input,
        arguments.policies,
        report_path=arguments.report,
        audit_path=arguments.audit,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    raise SystemExit(0 if report["runtime_status"] == "SUCCESS" else 1)


if __name__ == "__main__":
    main()
