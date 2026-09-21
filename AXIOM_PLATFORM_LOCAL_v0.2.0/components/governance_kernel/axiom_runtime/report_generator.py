"""RC-004 — structured report construction and atomic persistence."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from .common import RUNTIME_VERSION


def build_runtime_report(
    run_id: str,
    parser_result: dict[str, Any],
    policy_loader_result: dict[str, Any] | None,
    validation_result: dict[str, Any] | None,
    decision_result: dict[str, Any] | None,
) -> dict[str, Any]:
    """Build the complete runtime report without changing any decision."""
    parser_ok = parser_result.get("parser_status") == "SUCCESS"
    policy_ok = bool(policy_loader_result and policy_loader_result.get("policy_loader_status") == "SUCCESS")
    validation_ok = bool(validation_result and validation_result.get("validation_status") == "PASS")
    decision_ok = bool(decision_result and decision_result.get("decision_status") == "SUCCESS")
    runtime_status = "SUCCESS" if parser_ok and policy_ok and validation_ok and decision_ok else "FAIL"

    return {
        "runtime_version": RUNTIME_VERSION,
        "run_id": run_id,
        "runtime_status": runtime_status,
        "decision": decision_result.get("decision") if decision_ok else None,
        "risk_level": decision_result.get("risk_level") if decision_ok else None,
        "human_review": decision_result.get("human_review") if decision_ok else None,
        "reason": decision_result.get("reason") if decision_ok else "Runtime stopped or validation expectation failed.",
        "components": {
            "RC-001": parser_result,
            "SUP-001": policy_loader_result,
            "RC-002": validation_result,
            "RC-003": decision_result,
        },
    }


def write_report(report: dict[str, Any], output_path: str | Path) -> Path:
    """Write a report atomically as UTF-8 JSON."""
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=destination.parent, delete=False)
    temporary = Path(handle.name)
    try:
        with handle:
            json.dump(report, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
        os.replace(temporary, destination)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    return destination
