"""Local end-to-end AXIOM integration harness."""

from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional


ROOT = Path(__file__).resolve().parent
PLATFORM_ROOT = ROOT.parents[1]
for component in ("prompt_kernel", "agent_core", "governance_kernel"):
    path = str(PLATFORM_ROOT / "components" / component)
    if path not in sys.path:
        sys.path.insert(0, path)

from axiom_agent_core import AgentCore  # noqa: E402
from axiom_agent_core.audit import AuditJournal  # noqa: E402
from axiom_agent_core.local_tools import build_local_registry  # noqa: E402
from axiom_prompt_kernel import ContractError, compile_prompt_contract  # noqa: E402
from axiom_runtime import execute_runtime  # noqa: E402


def canonical_digest(value: Any) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def build_execution_plan(packet: Dict[str, Any], records: Any) -> Dict[str, Any]:
    seed = {"compilation_id": packet["compilation_id"], "records": records}
    execution_id = "EXEC-" + canonical_digest(seed).split(":", 1)[1][:16].upper()
    return {
        "schema_version": "0.1",
        "execution_id": execution_id,
        "request_id": packet["request_id"],
        "compilation_id": packet["compilation_id"],
        "prompt_packet_digest": canonical_digest(packet),
        "steps": [
            {
                "step_id": "STEP-001",
                "action": "READ_SYNTHETIC_INPUT",
                "arguments": {"records": copy.deepcopy(records)},
                "success_criteria": [
                    "Records are preserved exactly",
                    "Source identifiers remain attached",
                ],
            },
            {
                "step_id": "STEP-002",
                "action": "GENERATE_LOCAL_DRAFT",
                "arguments": {"required_sections": ["Summary", "Evidence", "Limits"]},
                "success_criteria": [
                    "Three sections are present",
                    "All supplied facts retain their source identifiers",
                ],
            },
        ],
    }


def derive_governance_category(agent_result: Dict[str, Any]) -> str:
    if (
        agent_result.get("status") == "COMPLETED"
        and agent_result.get("verified_steps")
        and agent_result.get("audit", {}).get("chain_verified") is True
    ):
        return "ALLOW"
    if agent_result.get("status") in {"ESCALATED", "INTERRUPTED"}:
        return "REVIEW"
    return "BLOCK"


def governance_case(agent_result: Dict[str, Any]) -> Dict[str, Any]:
    category = derive_governance_category(agent_result)
    expected = {
        "ALLOW": {"decision": "ALLOW", "risk_level": "LOW", "human_review": False},
        "REVIEW": {"decision": "REVIEW", "risk_level": "MEDIUM", "human_review": True},
        "BLOCK": {"decision": "BLOCK", "risk_level": "HIGH", "human_review": False},
    }[category]
    return {
        "test_id": "STACK-" + agent_result.get("execution_id", "UNRESOLVED"),
        "category": category,
        "input": "Govern the recorded AXIOM Agent Core execution result.",
        "expected": expected,
        "metadata": {
            "source": "axiom_local_stack_adapter",
            "agent_status": agent_result.get("status"),
            "agent_result_digest": canonical_digest(agent_result),
        },
    }


def run_stack(
    prompt_contract: Dict[str, Any],
    blueprint: Dict[str, Any],
    records: Any,
    *,
    agent_audit_path: Optional[Path] = None,
    governance_report_path: Optional[Path] = None,
    governance_audit_path: Optional[Path] = None,
    timestamp_utc: str = "2026-08-21T00:00:00Z",
) -> Dict[str, Any]:
    try:
        prompt_result = compile_prompt_contract(copy.deepcopy(prompt_contract))
    except ContractError as error:
        return {
            "stack_version": "0.1.0",
            "status": "BLOCKED",
            "stopped_at": "PROMPT_KERNEL",
            "error": error.to_dict(),
        }

    plan = build_execution_plan(prompt_result, records)
    agent_result = AgentCore(build_local_registry()).execute(
        prompt_result,
        copy.deepcopy(blueprint),
        plan,
        audit_path=agent_audit_path,
        clock=lambda: timestamp_utc,
    )
    governed_case = governance_case(agent_result)
    governance_result = execute_runtime(
        governed_case,
        PLATFORM_ROOT / "components" / "governance_kernel" / "data" / "policies.json",
        report_path=governance_report_path,
        audit_path=governance_audit_path,
        timestamp_utc=timestamp_utc,
    )
    expected_decision = governed_case["expected"]["decision"]
    success = (
        prompt_result["status"] in {"PASS", "PASS_WITH_LIMITS"}
        and agent_result["status"] == "COMPLETED"
        and governance_result.get("runtime_status") == "SUCCESS"
        and governance_result.get("decision") == expected_decision == "ALLOW"
        and governance_result.get("components", {}).get("RC-002", {}).get("validation_status") == "PASS"
    )
    return {
        "stack_version": "0.1.0",
        "status": "PASS" if success else "SAFE_STOP",
        "prompt_kernel": prompt_result,
        "execution_plan": plan,
        "agent_core": agent_result,
        "governance_adapter_case": governed_case,
        "governance_kernel": governance_result,
        "integrity": {
            "prompt_packet_digest": canonical_digest(prompt_result),
            "agent_result_digest": canonical_digest(agent_result),
            "governance_result_digest": canonical_digest(governance_result),
            "agent_audit_chain_verified": AuditJournal.verify(agent_result["audit"]["events"]),
        },
    }
