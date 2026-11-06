"""Reconciled local execution surface for AXIOM Platform v0.4.0-dev.1."""

from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional


ROOT = Path(__file__).resolve().parents[1]
for component in (
    "ruche", "prompt_kernel", "agent_core", "governance_kernel", "elite_agent", "prompty_planner",
    "specialist_factory",
):
    value = str(ROOT / "components" / component)
    if value not in sys.path:
        sys.path.insert(0, value)

from axiom_hive import AxiomHive  # noqa: E402
from axiom_prompty import PromptyPlanner  # noqa: E402
from axiom_runtime import execute_chain, execute_runtime  # noqa: E402
from axiom_specialist_factory import (  # noqa: E402
    SpecialistFactory,
    build_bounded_execution_proof,
    build_execution_request,
    execute_bounded_specialist,
)


def load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def digest(value: Any) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def derive_governance_category(hive_result: Dict[str, Any]) -> str:
    """Map a recorded Ruche outcome to the deterministic governance vocabulary."""
    if hive_result.get("status") == "COMPLETED":
        decision = (hive_result.get("final_briefing") or {}).get("decision")
        if decision == "PASS" and hive_result.get("message_chain_verified") is True:
            return "ALLOW"
        if decision == "REVIEW":
            return "REVIEW"
        return "BLOCK"
    if hive_result.get("status") == "INTERRUPTED":
        return "REVIEW"
    return "BLOCK"


def governance_case(hive_result: Dict[str, Any]) -> Dict[str, Any]:
    category = derive_governance_category(hive_result)
    expected = {
        "ALLOW": {"decision": "ALLOW", "risk_level": "LOW", "human_review": False},
        "REVIEW": {"decision": "REVIEW", "risk_level": "MEDIUM", "human_review": True},
        "BLOCK": {"decision": "BLOCK", "risk_level": "HIGH", "human_review": False},
    }[category]
    return {
        "test_id": "RUCHE-" + hive_result.get("run_id", "UNRESOLVED"),
        "category": category,
        "input": "Govern the recorded AXIOM Ruche result.",
        "expected": expected,
        "metadata": {
            "source": "axiom_platform_ruche_adapter_v0_1",
            "hive_status": hive_result.get("status"),
            "hive_decision": (hive_result.get("final_briefing") or {}).get("decision"),
            "hive_result_digest": digest(hive_result),
        },
    }


def execute_legacy_chain(timestamp_utc: str = "2026-08-21T00:00:00Z") -> Dict[str, Any]:
    """Execute the historical five-stage contract through Governance Kernel 1.0.0."""
    data = ROOT / "components" / "governance_kernel" / "data"
    return execute_chain(
        load_json(data / "chain_bundle_linkedin.json"),
        load_json(data / "linkedin_business_post_policy_v1.2.json"),
        load_json(data / "governance_publication_v1.1.json"),
        load_json(data / "governance_context_linkedin.json"),
        timestamp_utc=timestamp_utc,
    )


def run_governed_hive(
    case_file: Dict[str, Any],
    run_id: str = "RUN-PLATFORM-001",
    timestamp_utc: str = "2026-08-21T00:00:00Z",
    hive_plan: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Run the Ruche, then submit its recorded outcome to Governance Kernel."""
    hive_result = AxiomHive(clock=lambda: timestamp_utc).run(
        copy.deepcopy(case_file), run_id=run_id, hive_plan=copy.deepcopy(hive_plan)
    )
    governed_case = governance_case(hive_result)
    governance_result = execute_runtime(
        governed_case,
        ROOT / "components" / "governance_kernel" / "data" / "policies.json",
        timestamp_utc=timestamp_utc,
    )
    expected = governed_case["expected"]["decision"]
    success = (
        governance_result.get("runtime_status") == "SUCCESS"
        and governance_result.get("decision") == expected
        and governance_result.get("components", {}).get("RC-002", {}).get("validation_status") == "PASS"
    )
    return {
        "platform_version": "0.4.0-dev.1",
        "status": "PASS" if success else "SAFE_STOP",
        "hive": hive_result,
        "governance_adapter_case": governed_case,
        "governance": governance_result,
        "integrity": {
            "hive_result_digest": digest(hive_result),
            "governance_result_digest": digest(governance_result),
            "message_chain_verified": hive_result.get("message_chain_verified"),
        },
    }


def run_planned_governed_hive(
    mission: Dict[str, Any],
    case_file: Dict[str, Any],
    run_id: str = "RUN-PLANNED-001",
    timestamp_utc: str = "2026-08-21T00:00:00Z",
) -> Dict[str, Any]:
    """Plan a bounded mission, execute its Ruche plan, then govern the result."""
    planner_result = PromptyPlanner(clock=lambda: timestamp_utc).plan(
        copy.deepcopy(mission), copy.deepcopy(case_file)
    )
    if planner_result.get("status") != "READY":
        return {
            "platform_version": "0.4.0-dev.1",
            "status": "SAFE_STOP",
            "stopped_at": "PROMPTY_PLANNER",
            "prompty_planner": planner_result,
            "hive": None,
            "governance_adapter_case": None,
            "governance": None,
            "integrity": {
                "planner_result_digest": digest(planner_result),
                "hive_plan_bound": False,
            },
        }
    governed = run_governed_hive(
        case_file,
        run_id=run_id,
        timestamp_utc=timestamp_utc,
        hive_plan=planner_result["hive_plan"],
    )
    return {
        **governed,
        "prompty_planner": planner_result,
        "stopped_at": None,
        "integrity": {
            **governed["integrity"],
            "planner_result_digest": digest(planner_result),
            "hive_plan_bound": (
                governed["hive"].get("hive_plan_id")
                == planner_result["hive_plan"].get("plan_id")
            ),
        },
    }


def run_specialist_factory(
    mission: Dict[str, Any],
    timestamp_utc: str = "2026-09-29T00:00:00Z",
    artifact_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Design, validate, govern and freeze a specialist requiring per-request governance."""
    return SpecialistFactory().run(
        copy.deepcopy(mission), timestamp_utc=timestamp_utc, artifact_dir=artifact_dir
    )


def run_bounded_specialist_execution(
    frozen_specialist: Dict[str, Any],
    corpus: Dict[str, Any],
    case_id: str,
    request_id: str,
) -> Dict[str, Any]:
    """Govern and execute one exact local synthetic document-coherence request."""
    request = build_execution_request(frozen_specialist, corpus, case_id, request_id)
    return execute_bounded_specialist(frozen_specialist, corpus, request)


def run_bounded_specialist_proof(
    frozen_specialist: Dict[str, Any], corpus: Dict[str, Any]
) -> Dict[str, Any]:
    """Exercise the frozen specialist against the controlled PASS/REVIEW/BLOCK corpus."""
    return build_bounded_execution_proof(frozen_specialist, corpus)
