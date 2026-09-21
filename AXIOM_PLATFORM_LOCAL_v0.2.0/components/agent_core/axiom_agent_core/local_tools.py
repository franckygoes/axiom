"""Side-effect-free actions used by the local Agent Core demonstration."""

from __future__ import annotations

from typing import Any, Dict, List

from .control import ExecutionControl
from .errors import CoreError
from .registry import ActionDefinition, ActionRegistry, VerificationResult


def _read_synthetic_input(
    arguments: Dict[str, Any], context: Dict[str, Any], control: ExecutionControl
) -> Dict[str, Any]:
    control.checkpoint()
    if set(arguments) != {"records"} or not isinstance(arguments["records"], list):
        raise CoreError("ACTION_INPUT_ERROR", "READ_SYNTHETIC_INPUT expects only a records array")
    records: List[Dict[str, str]] = []
    source_ids = set()
    for index, raw in enumerate(arguments["records"]):
        if not isinstance(raw, dict) or set(raw) != {"source_id", "fact"}:
            raise CoreError("ACTION_INPUT_ERROR", "Synthetic record is invalid", "records[%d]" % index)
        source_id = raw["source_id"]
        fact = raw["fact"]
        if not isinstance(source_id, str) or not source_id.strip():
            raise CoreError("ACTION_INPUT_ERROR", "source_id must be a non-empty string")
        if not isinstance(fact, str) or not fact.strip():
            raise CoreError("ACTION_INPUT_ERROR", "fact must be a non-empty string")
        if source_id in source_ids:
            raise CoreError("ACTION_INPUT_ERROR", "source_id must be unique", source_id)
        source_ids.add(source_id)
        records.append({"source_id": source_id.strip(), "fact": fact.strip()})
    if not records:
        raise CoreError("ACTION_INPUT_ERROR", "At least one synthetic record is required")
    return {"records": records, "record_count": len(records)}


def _verify_synthetic_input(
    step: Dict[str, Any], output: Any, context: Dict[str, Any], control: ExecutionControl
) -> VerificationResult:
    control.checkpoint()
    expected = step["arguments"]["records"]
    valid = (
        isinstance(output, dict)
        and output.get("records") == expected
        and output.get("record_count") == len(expected)
    )
    return VerificationResult(
        status="PASS" if valid else "FAIL",
        evidence={"source_ids": [item["source_id"] for item in expected]},
        confidence_milli=1000 if valid else 0,
        summary="Synthetic records preserved exactly." if valid else "Synthetic records changed.",
    )


def _generate_local_draft(
    arguments: Dict[str, Any], context: Dict[str, Any], control: ExecutionControl
) -> Dict[str, Any]:
    control.checkpoint()
    if set(arguments) != {"required_sections"} or not isinstance(arguments["required_sections"], list):
        raise CoreError("ACTION_INPUT_ERROR", "GENERATE_LOCAL_DRAFT expects required_sections")
    required_sections = arguments["required_sections"]
    if required_sections != ["Summary", "Evidence", "Limits"]:
        raise CoreError("ACTION_INPUT_ERROR", "Local demonstration supports exactly three governed sections")
    previous = context.get("last_output")
    if not isinstance(previous, dict) or not isinstance(previous.get("records"), list):
        raise CoreError("MISSING_PRIOR_EVIDENCE", "Verified synthetic records are required")
    evidence_lines = ["- [%s] %s" % (item["source_id"], item["fact"]) for item in previous["records"]]
    markdown = "\n".join(
        [
            "# Summary",
            "",
            "Local note compiled only from the supplied synthetic records.",
            "",
            "# Evidence",
            "",
        ]
        + evidence_lines
        + ["", "# Limits", "", "Synthetic local demonstration; no external publication."]
    )
    return {"format": "markdown", "content": markdown, "source_count": len(evidence_lines)}


def _verify_local_draft(
    step: Dict[str, Any], output: Any, context: Dict[str, Any], control: ExecutionControl
) -> VerificationResult:
    control.checkpoint()
    previous = context.get("last_output") or {}
    records = previous.get("records", []) if isinstance(previous, dict) else []
    content = output.get("content", "") if isinstance(output, dict) else ""
    section_checks = all("# %s" % section in content for section in step["arguments"]["required_sections"])
    evidence_checks = all(
        "[%s] %s" % (item["source_id"], item["fact"]) in content for item in records
    )
    count_check = isinstance(output, dict) and output.get("source_count") == len(records)
    valid = bool(records) and section_checks and evidence_checks and count_check
    return VerificationResult(
        status="PASS" if valid else "FAIL",
        evidence={
            "required_sections_present": section_checks,
            "source_facts_preserved": evidence_checks,
            "source_count_matches": count_check,
        },
        confidence_milli=1000 if valid else 0,
        summary="Draft structure and source facts verified." if valid else "Draft verification failed.",
    )


def build_local_registry() -> ActionRegistry:
    registry = ActionRegistry()
    registry.register(
        ActionDefinition(
            name="READ_SYNTHETIC_INPUT",
            handler=_read_synthetic_input,
            verifier=_verify_synthetic_input,
            side_effect="NONE",
        )
    )
    registry.register(
        ActionDefinition(
            name="GENERATE_LOCAL_DRAFT",
            handler=_generate_local_draft,
            verifier=_verify_local_draft,
            side_effect="NONE",
        )
    )
    return registry
