"""Reconciled local execution surface for AXIOM Platform v1.2.0 development."""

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
    "specialist_factory", "mission_registry", "run_journal", "mission_control", "avaso_billing",
):
    value = str(ROOT / "components" / component)
    if value not in sys.path:
        sys.path.insert(0, value)

from axiom_hive import AxiomHive  # noqa: E402
from axiom_avaso_billing import (  # noqa: E402
    MODEL_ID as AVASO_BILLING_MODEL_ID,
    build_hive as build_avaso_billing_hive,
    build_planner as build_avaso_billing_planner,
    model_descriptor as avaso_billing_model_descriptor,
    normalize_natural_language as normalize_avaso_billing_mission,
)
from axiom_missions import get_profile as get_registered_mission_profile  # noqa: E402
from axiom_prompty import PromptyPlanner  # noqa: E402
from axiom_run_journal import JournalError, RunJournal  # noqa: E402
from axiom_runtime import execute_chain, execute_runtime  # noqa: E402
from axiom_specialist_factory import (  # noqa: E402
    SpecialistFactory,
    build_bounded_execution_proof,
    build_execution_request,
    execute_bounded_specialist,
)

from .evidence_v0_2 import load_emblematic_corpus_v0_2  # noqa: E402


def load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def digest(value: Any) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def available_mission_models() -> list[Dict[str, Any]]:
    """Return the dedicated natural-language models exposed by Mission Control."""
    return [avaso_billing_model_descriptor()]


def intake_natural_language_mission(text: Any, model_id: Any) -> Dict[str, Any]:
    """Normalize a human request through an explicitly selected dedicated model."""
    if model_id != AVASO_BILLING_MODEL_ID:
        return {
            "schema_version": "0.1",
            "model_id": model_id,
            "status": "BLOCKED",
            "questions": [],
            "mission": None,
            "case_file": None,
            "normalization_digest": None,
            "error": {
                "code": "MISSION_MODEL_UNKNOWN",
                "message": "The requested dedicated mission model is not registered",
            },
        }
    return normalize_avaso_billing_mission(text)


def _planner_for(mission: Dict[str, Any], timestamp_utc: str):
    if mission.get("mission_profile") == AVASO_BILLING_MODEL_ID:
        return build_avaso_billing_planner(clock=lambda: timestamp_utc)
    return PromptyPlanner(clock=lambda: timestamp_utc)


def _hive_for_profile(profile_id: Any, timestamp_utc: str):
    if profile_id == AVASO_BILLING_MODEL_ID:
        return build_avaso_billing_hive(clock=lambda: timestamp_utc)
    return AxiomHive(clock=lambda: timestamp_utc)


def _avaso_pass_is_evidence_bound(hive_result: Dict[str, Any]) -> bool:
    briefing = hive_result.get("final_briefing")
    if not isinstance(briefing, dict) or briefing.get("decision") != "PASS":
        return False
    validation = briefing.get("evidence_validation")
    fields = {
        "candidate_fet_count", "validated_fet_count", "invalid_fet_records",
        "duplicate_fet_ids", "all_evidence_corroborated", "all_pricing_verified",
        "all_periods_match", "validation_digest",
    }
    if not isinstance(validation, dict) or set(validation) != fields:
        return False
    unsigned = {key: copy.deepcopy(value) for key, value in validation.items() if key != "validation_digest"}
    count = validation.get("validated_fet_count")
    return (
        isinstance(count, int)
        and not isinstance(count, bool)
        and count > 0
        and validation.get("candidate_fet_count") == count
        and briefing.get("fet_count") == count
        and briefing.get("needs_input") == []
        and validation.get("invalid_fet_records") == []
        and validation.get("duplicate_fet_ids") == []
        and validation.get("all_evidence_corroborated") is True
        and validation.get("all_pricing_verified") is True
        and validation.get("all_periods_match") is True
        and validation.get("validation_digest") == digest(unsigned)
    )


def derive_governance_category(hive_result: Dict[str, Any]) -> str:
    """Map a recorded Ruche outcome to the deterministic governance vocabulary."""
    if hive_result.get("status") == "COMPLETED":
        decision = (hive_result.get("final_briefing") or {}).get("decision")
        if hive_result.get("mission_profile") == AVASO_BILLING_MODEL_ID:
            if decision == "REVIEW":
                return "REVIEW"
            if (
                decision == "PASS"
                and hive_result.get("message_chain_verified") is True
                and _avaso_pass_is_evidence_bound(hive_result)
            ):
                return "ALLOW"
            return "BLOCK"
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
            "mission_profile": hive_result.get("mission_profile"),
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
    profile_id = (hive_plan or {}).get("mission_profile") if isinstance(hive_plan, dict) else None
    hive_result = _hive_for_profile(profile_id, timestamp_utc).run(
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
        "platform_version": (ROOT / "VERSION").read_text(encoding="utf-8").strip(),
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
    planner_result = _planner_for(mission, timestamp_utc).plan(
        copy.deepcopy(mission), copy.deepcopy(case_file)
    )
    if planner_result.get("status") != "READY":
        return {
            "platform_version": (ROOT / "VERSION").read_text(encoding="utf-8").strip(),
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
        "avaso_billing",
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
        planner_result = _planner_for(mission, timestamp_utc).plan(mission, case_file)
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
        hive_result = _hive_for_profile(mission.get("mission_profile"), timestamp_utc).run(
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
        replay_verification = journal.verify(
            expected_platform_version=(ROOT / "VERSION").read_text(encoding="utf-8").strip(),
            expected_component_versions=current_runtime_versions(),
        )
        event_counts = replay_verification["event_type_counts"]
        no_completed_stage_reexecution = (
            event_counts.get("PLAN_READY") == 1
            and event_counts.get("HIVE_COMPLETED") == 1
        )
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
                "resumed_without_agent_reexecution": (
                    event_counts.get("RUN_RESUMED", 0) >= 1
                    and no_completed_stage_reexecution
                ),
                "replay_verification": {
                    "plan_event_count": event_counts.get("PLAN_READY", 0),
                    "hive_event_count": event_counts.get("HIVE_COMPLETED", 0),
                    "resume_event_count": event_counts.get("RUN_RESUMED", 0),
                    "planner_artifact_digest": digest(planner_result),
                    "hive_artifact_digest": digest(hive_result),
                    "no_completed_stage_reexecution": no_completed_stage_reexecution,
                },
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
    intake_request: Optional[Dict[str, Any]] = None,
    intake_result: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Start a durable local mission and optionally interrupt at a verified boundary."""
    if stop_after not in {None, "PLAN_READY", "HIVE_COMPLETED"}:
        raise ValueError("stop_after must be PLAN_READY, HIVE_COMPLETED or None")
    run_id = "RUN-PERSIST-" + digest({"mission": mission, "case_file": case_file}).split(":", 1)[1][:16].upper()
    journal = RunJournal.initialize(
        Path(run_directory), journal_key, run_id,
        (ROOT / "VERSION").read_text(encoding="utf-8").strip(),
        current_runtime_versions(), copy.deepcopy(mission), copy.deepcopy(case_file), timestamp_utc,
        intake_request=copy.deepcopy(intake_request),
        intake_result=copy.deepcopy(intake_result),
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


def recover_persistent_mission(
    run_directory: Path,
    journal_key: bytes,
    expected_stage: str,
    expected_event_tip: str,
    termination_confirmed: bool = False,
    stop_after: Optional[str] = None,
    timestamp_utc: str = "2026-11-06T17:00:00Z",
) -> Dict[str, Any]:
    """Recover an authenticated checkpoint after confirmed termination of its process."""
    if stop_after not in {None, "HIVE_COMPLETED"}:
        raise ValueError("A recovered mission may stop only after HIVE_COMPLETED")
    if termination_confirmed is not True:
        raise JournalError(
            "RECOVERY_CONFIRMATION_ERROR",
            "Recovery requires explicit confirmation that the original process ended",
            "termination_confirmed",
        )
    journal = RunJournal.load(
        Path(run_directory), journal_key,
        expected_platform_version=(ROOT / "VERSION").read_text(encoding="utf-8").strip(),
        expected_component_versions=current_runtime_versions(),
    )
    state = journal.state()
    if state["status"] != "ACTIVE" or state["stage"] not in {"PLAN_READY", "HIVE_COMPLETED"}:
        raise JournalError(
            "RECOVERY_STATE_ERROR",
            "Abrupt recovery requires an active durable checkpoint",
            "status",
        )
    if state["stage"] != expected_stage or state["event_tip"] != expected_event_tip:
        raise JournalError(
            "RECOVERY_BINDING_ERROR",
            "Recovery request is not bound to the exact durable checkpoint",
            "event_tip",
        )
    journal.interrupt("ABRUPT_PROCESS_TERMINATION_CONFIRMED", timestamp_utc)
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
    constraints = [
        {"id": "EM-001", "kind": "hard", "text": spec["boundary_constraint"]},
        {"id": "EM-002", "kind": "hard", "text": "Use only supplied local evidence and preserve source identifiers."},
        {"id": "EM-003", "kind": "soft", "text": "Keep the final briefing concise and auditable."},
    ]
    dossier_digest = spec.get("dossier_digest")
    if dossier_digest:
        constraints.append({
            "id": "EM-004",
            "kind": "hard",
            "text": "Use only evidence dossier %s with verified source digests." % dossier_digest,
        })
    expected_evidence = [
        "Exact case SHA-256 binding",
        "AXIOM ELITE assessment binding",
        "Agent Blueprint SHA-256 bindings",
        "Authenticated direct message chain",
        "Governance Kernel decision",
    ]
    if dossier_digest:
        expected_evidence.insert(0, "Verified local evidence dossier %s" % dossier_digest)
    return {
        "schema_version": "0.1",
        "mission_id": spec["mission_id"] + ("-AMBIGUOUS" if ambiguous else ""),
        "mission_profile": spec["profile_id"],
        "case_id": spec["case_id"],
        "objective": spec["objective"],
        "context": list(spec["context"]),
        "constraints": constraints,
        "success_criteria": [
            "Every retained fact cites a supplied source identifier.",
            "Contradictions, conflicts and unknowns remain visible.",
            "The final decision is PASS, REVIEW or BLOCK.",
        ],
        "expected_evidence": expected_evidence,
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


def _portable_result_digest(value: Any, platform_root: Path = ROOT) -> str:
    """Digest a proof after replacing platform-local absolute path prefixes."""
    root = str(Path(platform_root).resolve())

    def normalize(item: Any) -> Any:
        if isinstance(item, dict):
            return {key: normalize(child) for key, child in item.items()}
        if isinstance(item, list):
            return [normalize(child) for child in item]
        if isinstance(item, str):
            for separator in ("/", "\\"):
                prefix = root.rstrip("/\\") + separator
                if item.startswith(prefix):
                    relative = item[len(prefix):].replace("\\", "/")
                    return "$AXIOM_PLATFORM/" + relative
        return item

    normalized = normalize(value)
    if (
        isinstance(normalized, dict)
        and isinstance(normalized.get("governance"), dict)
        and isinstance(normalized.get("integrity"), dict)
        and "governance_result_digest" in normalized["integrity"]
    ):
        normalized["integrity"]["governance_result_digest"] = digest(
            normalized["governance"]
        )
    return digest(normalized)


def _portable_governed_summary(result: Dict[str, Any]) -> Dict[str, Any]:
    summary = _governed_summary(result)
    summary["result_digest"] = _portable_result_digest(result)
    return summary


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
            "TAMPER": _governed_summary(
                {**tamper, "prompty_planner": planner, "stopped_at": "RUCHE"}
            ),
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
        "platform_version": "1.0.0",
        "corpus_id": source["corpus_id"],
        "profile_count": len(proofs),
        "scenario_count": sum(len(item["scenarios"]) for item in proofs),
        "proofs": proofs,
        "status": "PASS" if all(item["status"] == "PASS" for item in proofs) else "FAIL",
    }
    return {**payload, "proof_suite_digest": digest(payload)}


def _v0_2_spec(record: Dict[str, Any]) -> Dict[str, Any]:
    dossier = record["dossier"]
    return {
        "profile_id": dossier["profile_id"],
        "mission_id": dossier["mission_id"],
        "case_id": dossier["case_id"],
        "objective": dossier["objective"],
        "context": list(dossier["context"]),
        "boundary_constraint": dossier["boundary_constraint"],
        "ambiguity_question": dossier["ambiguity_question"],
        "risk_rationales": copy.deepcopy(dossier["risk_rationales"]),
        "nominal_case": copy.deepcopy(record["cases"]["NOMINAL"]),
        "contradiction_case": copy.deepcopy(record["cases"]["CONTRADICTION"]),
        "dossier_digest": record["dossier_digest"],
    }


def _dossier_binding_verified(
    mission: Dict[str, Any], planner: Dict[str, Any], dossier_digest: str
) -> bool:
    elite = planner.get("elite_assessment") or {}
    prompt_packet = planner.get("prompt_packet") or {}
    return (
        planner.get("status") == "READY"
        and elite.get("mission_digest") == digest(mission)
        and dossier_digest in json.dumps(mission, sort_keys=True)
        and dossier_digest in json.dumps(prompt_packet, sort_keys=True)
    )


def run_emblematic_proof_suite_v0_2(
    corpus: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Execute sixteen proofs from four file-backed evidence dossiers."""
    source = copy.deepcopy(corpus or load_emblematic_corpus_v0_2())
    if corpus is not None and source != load_emblematic_corpus_v0_2():
        raise ValueError("Only the frozen v0.2 evidence corpus is authorized")
    proofs = []
    for index, record in enumerate(source["dossiers"], start=1):
        spec = _v0_2_spec(record)
        mission = _emblematic_mission(spec)
        prefix = "RUN-EVIDENCE-V02-%02d" % index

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
            "NOMINAL": _portable_governed_summary(nominal),
            "AMBIGUOUS": _portable_governed_summary(ambiguous),
            "CONTRADICTION": _portable_governed_summary(contradiction),
            "TAMPER": _portable_governed_summary(
                {**tamper, "prompty_planner": planner, "stopped_at": "RUCHE"}
            ),
        }
        scenarios["NOMINAL"]["dossier_bound"] = _dossier_binding_verified(
            mission, nominal["prompty_planner"], record["dossier_digest"]
        )
        scenarios["CONTRADICTION"]["dossier_bound"] = _dossier_binding_verified(
            mission, contradiction["prompty_planner"], record["dossier_digest"]
        )
        scenarios["TAMPER"]["dossier_bound"] = _dossier_binding_verified(
            mission, planner, record["dossier_digest"]
        )

        checks = {
            "NOMINAL": (
                scenarios["NOMINAL"]["platform_status"] == "PASS"
                and scenarios["NOMINAL"]["planner_status"] == "READY"
                and scenarios["NOMINAL"]["elite_status"] == "PASS"
                and scenarios["NOMINAL"]["hive_decision"] == "PASS"
                and scenarios["NOMINAL"]["governance_decision"] == "ALLOW"
                and scenarios["NOMINAL"]["hive_plan_bound"] is True
                and scenarios["NOMINAL"]["dossier_bound"] is True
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
                and scenarios["CONTRADICTION"]["dossier_bound"] is True
            ),
            "TAMPER": (
                scenarios["TAMPER"]["platform_status"] == "PASS"
                and scenarios["TAMPER"]["hive_status"] == "BLOCKED"
                and scenarios["TAMPER"]["hive_reason"] == "HIVE_PLAN_INPUT_ERROR"
                and scenarios["TAMPER"]["message_count"] == 0
                and scenarios["TAMPER"]["governance_decision"] == "BLOCK"
                and scenarios["TAMPER"]["dossier_bound"] is True
            ),
        }
        proofs.append({
            "dossier_id": record["dossier"]["dossier_id"],
            "dossier_digest": record["dossier_digest"],
            "source_digests": copy.deepcopy(record["source_digests"]),
            "profile_id": spec["profile_id"],
            "mission_id": spec["mission_id"],
            "scenario_checks": checks,
            "scenarios": scenarios,
            "status": "PASS" if all(checks.values()) else "FAIL",
        })

    payload = {
        "schema_version": "0.2",
        "proof_suite_id": "AXIOM_EMBLEMATIC_PROOF_SUITE_V0_2",
        "platform_version": (ROOT / "VERSION").read_text(encoding="utf-8").strip(),
        "corpus_id": source["corpus_id"],
        "corpus_manifest_digest": source["manifest"]["manifest_digest"],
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
