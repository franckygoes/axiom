"""Linear AXIOM Validation Runtime v1.0 orchestration."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .audit_logger import append_audit_record, build_audit_record
from .common import stable_run_id
from .decision_rules import apply_decision_rules
from .parser import parse_test_case
from .policy_loader import load_policies
from .report_generator import build_runtime_report, write_report
from .validation_engine import validate_outcome


def execute_runtime(
    input_source: str | Path | dict[str, Any],
    policy_source: str | Path | dict[str, Any],
    *,
    report_path: str | Path | None = None,
    audit_path: str | Path | None = None,
    timestamp_utc: str | None = None,
) -> dict[str, Any]:
    """Execute every component in fixed order and optionally persist evidence."""
    parser_result = parse_test_case(input_source)
    run_id = stable_run_id(parser_result)
    policy_result: dict[str, Any] | None = None
    validation_result: dict[str, Any] | None = None
    decision_result: dict[str, Any] | None = None

    if parser_result.get("parser_status") == "SUCCESS":
        policy_result = load_policies(policy_source)
        run_id = stable_run_id(parser_result["test_case"], policy_result.get("metadata", policy_result))
        if policy_result.get("policy_loader_status") == "SUCCESS":
            validation_result = validate_outcome(parser_result, policy_result)
            decision_result = apply_decision_rules(validation_result)

    report = build_runtime_report(run_id, parser_result, policy_result, validation_result, decision_result)
    if report_path is not None:
        write_report(report, report_path)
    if audit_path is not None:
        append_audit_record(build_audit_record(report, timestamp_utc), audit_path)
    return report
