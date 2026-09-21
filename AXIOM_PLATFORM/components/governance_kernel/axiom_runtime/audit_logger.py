"""RC-005 — append-only JSONL audit evidence."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .common import canonical_json, utc_now


def build_audit_record(report: dict[str, Any], timestamp_utc: str | None = None) -> dict[str, Any]:
    """Extract a concise audit record from an immutable runtime report."""
    return {
        "timestamp_utc": timestamp_utc or utc_now(),
        "runtime_version": report["runtime_version"],
        "run_id": report["run_id"],
        "runtime_status": report["runtime_status"],
        "decision": report.get("decision"),
        "risk_level": report.get("risk_level"),
        "human_review": report.get("human_review"),
    }


def append_audit_record(record: dict[str, Any], audit_path: str | Path) -> Path:
    """Append one canonical record without rewriting existing evidence."""
    destination = Path(audit_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(canonical_json(record))
        stream.write("\n")
    return destination
