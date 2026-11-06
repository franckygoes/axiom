"""Reconciled local execution surface for AXIOM Platform v0.7.0-dev.1."""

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
    "specialist_factory", "mission_registry", "run_journal", "mission_control",
):
    value = str(ROOT / "components" / component)
    if value not in sys.path:
        sys.path.insert(0, value)

from axiom_hive import AxiomHive  # noqa: E402
from axiom_missions import get_profile as get_registered_mission_profile  # noqa: E402
from axiom_prompty import PromptyPlanner  # noqa: E402
from axiom_run_journal import RunJournal  # noqa: E402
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
    return govern_recorded_hive_result(hive_result, timestamp_utc=timestamp_utc)


def govern_recorded_hive_result(
    hive_result: Dict[str, Any],
    timestamp_utc: str = "2026-08-21T00:00:00Z",
) -> Dict[str, Any]:
    """Govern an exact persisted Ruche result without executing its agents again."""
    hive_result = copy.deepcopy(hive_result)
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
        "platform_version": "0.7.0-dev.1",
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
            "platform_version": "0.7.0-dev.1",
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


def current_runtime_versions() -> Dict[str, str]:
    """Return the exact local component versions required for a safe resume."""
    components = (
        "governance_kernel", "prompt_kernel", "agent_core", "elite_agent", "mission_registry",
        "prompty_planner", "ruche", "specialist_factory", "run_journal", "mission_control",
    )
    return {
        component: (ROOT / "components" / component / "VERSION").read_text(encoding="utf-8").strip()
        for component in components
    }


def _persistent_summary(journal: RunJournal, result: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    state = journal.state()
    verification = journal.verify(
        expected_platform_version=(ROOT / "VERSION").read_text(encoding="utf-8").strip(),
        expected_component_versions=current_runtime_versions(),
    )
    return {
        "schema_version": "0.1",
        "persistence_version": "0.1.0",
        "run_id": state["run_id"],
        "status": state["status"],
        "stage": state["stage"],
        "journal_verification": verification,
        "result": copy.deepcopy(result),
    }


def _continue_persistent_mission(
    journal: RunJournal,
    stop_after: Optional[str],
    timestamp_utc: str,
) -> Dict[str, Any]:
    state = journal.state()
    mission = journal.read_artifact("mission.json")
    case_file = journal.read_artifact("case_file.json")

    if state["stage"] == "MISSION_ACCEPTED":
        planner_result = PromptyPlanner(clock=lambda: timestamp_utc).plan(mission, case_file)
        if planner_result.get("status") != "READY":
            journal.record(
                "PLANNER_STOPPED", "COMPLETED", "PLANNER_STOPPED", "planner_result.json",
                planner_result, timestamp_utc,
                {"planner_status": planner_result.get("status")},
            )
            return _persistent_summary(journal, planner_result)
        journal.record(
            "PLAN_READY", "ACTIVE", "PLAN_READY", "planner_result.json",
            planner_result, timestamp_utc,
            {
                "plan_id": planner_result["hive_plan"]["plan_id"],
                "elite_assessment_id": planner_result["elite_assessment"]["assessment_id"],
            },
        )
        if stop_after == "PLAN_READY":
            journal.interrupt("CONTROLLED_STOP_AFTER_PLAN_READY", timestamp_utc)
            return _persistent_summary(journal)
        state = journal.state()

    if state["stage"] == "PLAN_READY":
        planner_result = journal.read_artifact("planner_result.json")
        hive_result = AxiomHive(clock=lambda: timestamp_utc).run(
            case_file,
            run_id=state["run_id"],
            hive_plan=planner_result["hive_plan"],
        )
        journal.record(
            "HIVE_COMPLETED", "ACTIVE", "HIVE_COMPLETED", "hive_result.json",
            hive_result, timestamp_utc,
            {
                "hive_status": hive_result.get("status"),
                "message_count": hive_result.get("message_count"),
                "message_chain_verified": hive_result.get("message_chain_verified"),
            },
        )
        if stop_after == "HIVE_COMPLETED":
            journal.interrupt("CONTROLLED_STOP_AFTER_HIVE_COMPLETED", timestamp_utc)
            return _persistent_summary(journal)
        state = journal.state()

    if state["stage"] == "HIVE_COMPLETED":
        planner_result = journal.read_artifact("planner_result.json")
        hive_result = journal.read_artifact("hive_result.json")
        governed = govern_recorded_hive_result(hive_result, timestamp_utc=timestamp_utc)
        final_result = {
            **governed,
            "prompty_planner": planner_result,
            "stopped_at": None,
            "integrity": {
                **governed["integrity"],
                "planner_result_digest": digest(planner_result),
                "hive_plan_bound": (
                    hive_result.get("hive_plan_id")
                    == (planner_result.get("hive_plan") or {}).get("plan_id")
                ),
                "resumed_without_agent_reexecution": True,
            },
        }
        journal.record(
            "GOVERNANCE_COMPLETED", "COMPLETED", "GOVERNANCE_COMPLETED", "final_result.json",
            final_result, timestamp_utc,
            {"platform_status": final_result.get("status"), "decision": final_result["governance"].get("decision")},
        )
        return _persistent_summary(journal, final_result)

    if state["stage"] in {"PLANNER_STOPPED", "GOVERNANCE_COMPLETED"}:
        artifact = "planner_result.json" if state["stage"] == "PLANNER_STOPPED" else "final_result.json"
        return _persistent_summary(journal, journal.read_artifact(artifact))
    raise ValueError("Unsupported persistent stage: %s" % state["stage"])


def start_persistent_mission(
    mission: Dict[str, Any],
    case_file: Dict[str, Any],
    run_directory: Path,
    journal_key: bytes,
    stop_after: Optional[str] = None,
    timestamp_utc: str = "2026-11-06T17:00:00Z",
) -> Dict[str, Any]:
    """Start a durable local mission and optionally interrupt at a verified boundary."""
    if stop_after not in {None, "PLAN_READY", "HIVE_COMPLETED"}:
        raise ValueError("stop_after must be PLAN_READY, HIVE_COMPLETED or None")
    run_id = "RUN-PERSIST-" + digest({"mission": mission, "case_file": case_file}).split(":", 1)[1][:16].upper()
    journal = RunJournal.initialize(
        Path(run_directory), journal_key, run_id,
        (ROOT / "VERSION").read_text(encoding="utf-8").strip(),
        current_runtime_versions(), copy.deepcopy(mission), copy.deepcopy(case_file), timestamp_utc,
    )
    return _continue_persistent_mission(journal, stop_after, timestamp_utc)


def resume_persistent_mission(
    run_directory: Path,
    journal_key: bytes,
    stop_after: Optional[str] = None,
    timestamp_utc: str = "2026-11-06T17:00:00Z",
) -> Dict[str, Any]:
    """Resume an authenticated interrupted mission without replaying completed stages."""
    if stop_after not in {None, "HIVE_COMPLETED"}:
        raise ValueError("A resumed mission may stop only after HIVE_COMPLETED")
    journal = RunJournal.load(
        Path(run_directory), journal_key,
        expected_platform_version=(ROOT / "VERSION").read_text(encoding="utf-8").strip(),
        expected_component_versions=current_runtime_versions(),
    )
    journal.resume(timestamp_utc)
    return _continue_persistent_mission(journal, stop_after, timestamp_utc)


def load_emblematic_corpus() -> Dict[str, Any]:
    """Load and validate the closed four-domain v0.1 demonstration corpus."""
    corpus = load_json(ROOT / "examples" / "emblematic_missions" / "corpus_v0_1.json")
    if set(corpus) != {"schema_version", "corpus_id", "description", "missions"}:
        raise ValueError("Emblematic corpus fields are invalid")
    if corpus["schema_version"] != "0.1" or corpus["corpus_id"] != "AXIOM_EMBLEMATIC_MISSIONS_V0_1":
        raise ValueError("Emblematic corpus identity is invalid")
    missions = corpus["missions"]
    if not isinstance(missions, list) or len(missions) != 4:
        raise ValueError("Exactly four emblematic missions are required")
    identifiers = []
    required = {
        "profile_id", "mission_id", "case_id", "objective", "context", "boundary_constraint",
        "ambiguity_question", "risk_rationales", "nominal_case", "contradiction_case",
    }
    for item in missions:
        if not isinstance(item, dict) or set(item) != required:
            raise ValueError("Emblematic mission fields are invalid")
        registered = get_registered_mission_profile(item["profile_id"])
        if registered["required_scenarios"] != ["NOMINAL", "AMBIGUOUS", "CONTRADICTION", "TAMPER"]:
            raise ValueError("Emblematic mission scenario contract is incomplete")
        if item["nominal_case"].get("case_id") != item["case_id"]:
            raise ValueError("Nominal case binding is invalid")
        if item["contradiction_case"].get("case_id") != item["case_id"]:
            raise ValueError("Contradiction case binding is invalid")
        identifiers.append(item["profile_id"])
    if len(identifiers) != len(set(identifiers)):
        raise ValueError("Emblematic mission profiles are duplicated")
    return copy.deepcopy(corpus)


def _emblematic_mission(spec: Dict[str, Any], ambiguous: bool = False) -> Dict[str, Any]:
    uncertainty = []
    if ambiguous:
        uncertainty = [{
            "id": "BLOCKING-CORPUS-AUTHORITY",
            "question": spec["ambiguity_question"],
            "blocking": True,
        }]
    return {
        "schema_version": "0.1",
        "mission_id": spec["mission_id"] + ("-AMBIGUOUS" if ambiguous else ""),
        "mission_profile": spec["profile_id"],
        "case_id": spec["case_id"],
        "objective": spec["objective"],
        "context": list(spec["context"]),
        "constraints": [
            {"id": "EM-001", "kind": "hard", "text": spec["boundary_constraint"]},
            {"id": "EM-002", "kind": "hard", "text": "Use only supplied local evidence and preserve source identifiers."},
            {"id": "EM-003", "kind": "soft", "text": "Keep the final briefing concise and auditable."},
        ],
        "success_criteria": [
            "Every retained fact cites a supplied source identifier.",
            "Contradictions, conflicts and unknowns remain visible.",
            "The final decision is PASS, REVIEW or BLOCK.",
        ],
        "expected_evidence": [
            "Exact case SHA-256 binding",
            "AXIOM ELITE assessment binding",
            "Agent Blueprint SHA-256 bindings",
            "Authenticated direct message chain",
            "Governance Kernel decision",
        ],
        "uncertainties": uncertainty,
        "risk_inputs": {
            "consequence": {"rating": 1, "rationale": spec["risk_rationales"]["consequence"]},
            "ambiguity": {
                "rating": 4 if ambiguous else 2,
                "rationale": "Blocking corpus authority is declared." if ambiguous else "Evidence conflicts must remain explicit.",
            },
            "constraint_density": {"rating": 2, "rationale": "Closed mission, plan and evidence constraints apply."},
            "domain_sensitivity": {"rating": 2, "rationale": spec["risk_rationales"]["domain_sensitivity"]},
            "irreversibility": {"rating": 0, "rationale": "No external action or publication is allowed."},
            "verification_difficulty": {"rating": 2, "rationale": "Four agents and chained evidence must be verified."},
        },
        "execution_context": {
            "preferred_mode": "STRICT",
            "adaptive_justification": "",
            "requested_adaptation_level": "A0",
            "adaptation_required": False,
            "external_release": False,
            "automated_downstream": True,
            "formal_output": False,
            "human_gate_available": True,
        },
    }


def _governed_summary(result: Dict[str, Any]) -> Dict[str, Any]:
    planner = result.get("prompty_planner") or {}
    hive = result.get("hive") or {}
    governance = result.get("governance") or {}
    return {
        "platform_status": result.get("status"),
        "stopped_at": result.get("stopped_at"),
        "planner_status": planner.get("status"),
        "elite_status": (planner.get("elite_assessment") or {}).get("status"),
        "plan_id": (planner.get("hive_plan") or {}).get("plan_id"),
        "hive_status": hive.get("status"),
        "hive_reason": hive.get("reason"),
        "hive_decision": (hive.get("final_briefing") or {}).get("decision"),
        "hive_profile": hive.get("mission_profile"),
        "message_count": hive.get("message_count"),
        "message_chain_verified": hive.get("message_chain_verified"),
        "governance_decision": governance.get("decision"),
        "hive_plan_bound": (result.get("integrity") or {}).get("hive_plan_bound"),
        "result_digest": digest(result),
    }


def run_emblematic_proof_suite(corpus: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Execute NOMINAL, AMBIGUOUS, CONTRADICTION and TAMPER for four closed profiles."""
    source = copy.deepcopy(corpus or load_emblematic_corpus())
    if corpus is not None:
        canonical = load_emblematic_corpus()
        if source != canonical:
            raise ValueError("Only the frozen emblematic corpus is authorized")
    proofs = []
    for index, spec in enumerate(source["missions"], start=1):
        mission = _emblematic_mission(spec)
        prefix = "RUN-EMBLEMATIC-%02d" % index

        nominal = run_planned_governed_hive(
            mission, spec["nominal_case"], run_id=prefix + "-NOMINAL"
        )
        ambiguous = run_planned_governed_hive(
            _emblematic_mission(spec, ambiguous=True),
            spec["nominal_case"],
            run_id=prefix + "-AMBIGUOUS",
        )
        contradiction = run_planned_governed_hive(
            mission, spec["contradiction_case"], run_id=prefix + "-CONTRADICTION"
        )

        planner = PromptyPlanner().plan(mission, spec["nominal_case"])
        tampered_case = copy.deepcopy(spec["nominal_case"])
        tampered_case["signals"][0]["statement"] += " [TAMPERED AFTER PLANNING]"
        tamper = run_governed_hive(
            tampered_case,
            run_id=prefix + "-TAMPER",
            hive_plan=planner["hive_plan"],
        )

        scenarios = {
            "NOMINAL": _governed_summary(nominal),
            "AMBIGUOUS": _governed_summary(ambiguous),
            "CONTRADICTION": _governed_summary(contradiction),
            "TAMPER": _governed_summary({**tamper, "prompty_planner": planner, "stopped_at": "RUCHE"}),
        }
        checks = {
            "NOMINAL": (
                scenarios["NOMINAL"]["platform_status"] == "PASS"
                and scenarios["NOMINAL"]["planner_status"] == "READY"
                and scenarios["NOMINAL"]["elite_status"] == "PASS"
                and scenarios["NOMINAL"]["hive_decision"] == "PASS"
                and scenarios["NOMINAL"]["governance_decision"] == "ALLOW"
                and scenarios["NOMINAL"]["hive_plan_bound"] is True
            ),
            "AMBIGUOUS": (
                scenarios["AMBIGUOUS"]["platform_status"] == "SAFE_STOP"
                and scenarios["AMBIGUOUS"]["stopped_at"] == "PROMPTY_PLANNER"
                and scenarios["AMBIGUOUS"]["planner_status"] == "NEEDS_INPUT"
                and scenarios["AMBIGUOUS"]["hive_status"] is None
            ),
            "CONTRADICTION": (
                scenarios["CONTRADICTION"]["platform_status"] == "PASS"
                and scenarios["CONTRADICTION"]["planner_status"] == "READY"
                and scenarios["CONTRADICTION"]["hive_decision"] == "REVIEW"
                and scenarios["CONTRADICTION"]["governance_decision"] == "REVIEW"
            ),
            "TAMPER": (
                scenarios["TAMPER"]["platform_status"] == "PASS"
                and scenarios["TAMPER"]["hive_status"] == "BLOCKED"
                and scenarios["TAMPER"]["hive_reason"] == "HIVE_PLAN_INPUT_ERROR"
                and scenarios["TAMPER"]["message_count"] == 0
                and scenarios["TAMPER"]["governance_decision"] == "BLOCK"
            ),
        }
        proofs.append({
            "profile_id": spec["profile_id"],
            "mission_id": spec["mission_id"],
            "scenario_checks": checks,
            "scenarios": scenarios,
            "status": "PASS" if all(checks.values()) else "FAIL",
        })

    payload = {
        "schema_version": "0.1",
        "proof_suite_id": "AXIOM_EMBLEMATIC_PROOF_SUITE_V0_1",
        "platform_version": "0.7.0-dev.1",
        "corpus_id": source["corpus_id"],
        "profile_count": len(proofs),
        "scenario_count": sum(len(item["scenarios"]) for item in proofs),
        "proofs": proofs,
        "status": "PASS" if all(item["status"] == "PASS" for item in proofs) else "FAIL",
    }
    return {**payload, "proof_suite_digest": digest(payload)}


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
