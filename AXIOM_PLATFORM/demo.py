#!/usr/bin/env python3

import argparse
import json
import tempfile
from pathlib import Path

from axiom_platform import (
    execute_legacy_chain,
    run_emblematic_proof_suite,
    run_emblematic_proof_suite_v0_2,
    run_persistence_resilience_proof_suite,
    run_bounded_specialist_proof,
    run_planned_governed_hive,
    run_specialist_factory,
    start_persistent_mission,
    resume_persistent_mission,
)
from axiom_mission_control import MissionControlService


ROOT = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(description="AXIOM reconciled local platform demo")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    case_file = json.loads(
        (ROOT / "components" / "ruche" / "examples" / "fictional_crisis_case.json").read_text(encoding="utf-8")
    )
    mission = json.loads(
        (ROOT / "components" / "prompty_planner" / "examples" / "mission_fictional_crisis.json").read_text(encoding="utf-8")
    )
    specialist_mission = json.loads(
        (ROOT / "components" / "specialist_factory" / "examples" / "mission_document_coherence.json").read_text(encoding="utf-8")
    )
    specialist_corpus = json.loads(
        (ROOT / "components" / "specialist_factory" / "examples" / "synthetic_document_coherence_corpus_v0_1.json").read_text(encoding="utf-8")
    )
    legacy = execute_legacy_chain()
    governed_hive = run_planned_governed_hive(mission, case_file)
    specialist = run_specialist_factory(specialist_mission)
    bounded_proof = run_bounded_specialist_proof(
        specialist["artifacts"]["frozen_specialist"], specialist_corpus
    )
    emblematic_proof = run_emblematic_proof_suite()
    evidence_proof = run_emblematic_proof_suite_v0_2()
    persistence_proof = run_persistence_resilience_proof_suite()
    with tempfile.TemporaryDirectory() as holder:
        persistent_directory = Path(holder) / "run"
        persistent_interrupted = start_persistent_mission(
            mission,
            case_file,
            persistent_directory,
            b"axiom-local-demo-persistence-key-0001",
            stop_after="PLAN_READY",
        )
        persistent_final = resume_persistent_mission(
            persistent_directory,
            b"axiom-local-demo-persistence-key-0001",
        )
    with tempfile.TemporaryDirectory() as holder:
        control = MissionControlService(
            Path(holder), b"axiom-mission-control-platform-demo-key"
        )
        controlled_plan = control.start(mission, case_file)
        controlled_hive = control.approve(
            controlled_plan["run_id"],
            "LOCAL-PLATFORM-DEMO-REVIEWER",
            "Exact local plan reviewed for the platform demonstration.",
        )
        controlled_final = control.resume(controlled_plan["run_id"])
    legacy_payload = (legacy.get("decision") or {}).get("payload") or {}
    hive = governed_hive.get("hive") or {}
    governance = governed_hive.get("governance") or {}
    planner = governed_hive.get("prompty_planner") or {}
    valid = (
        legacy.get("runtime_status") == "SUCCESS"
        and legacy_payload.get("content_decision") == "ACCEPT"
        and legacy_payload.get("governance_decision") == "REVIEW"
        and governed_hive.get("status") == "PASS"
        and planner.get("status") == "READY"
        and (planner.get("elite_assessment") or {}).get("status") == "PASS"
        and (planner.get("prompt_packet") or {}).get("status") == "PASS"
        and (planner.get("agent_core") or {}).get("status") == "COMPLETED"
        and governed_hive.get("integrity", {}).get("hive_plan_bound") is True
        and hive.get("status") == "COMPLETED"
        and (hive.get("final_briefing") or {}).get("decision") == "REVIEW"
        and governance.get("decision") == "REVIEW"
        and specialist.get("status") == "FROZEN"
        and specialist.get("artifacts", {}).get("validation_report", {}).get("status") == "PASS"
        and specialist.get("artifacts", {}).get("governance_decision", {}).get("decision") == "PASS"
        and specialist.get("artifacts", {}).get("frozen_specialist", {}).get("execution_authorization") == "PER_REQUEST_GOVERNANCE_REQUIRED"
        and specialist.get("audit", {}).get("chain_verified") is True
        and bounded_proof.get("status") == "PASS"
        and bounded_proof.get("decisions") == ["PASS", "REVIEW", "BLOCK"]
        and bounded_proof.get("governance_decisions") == ["ALLOW", "REVIEW", "BLOCK"]
        and bounded_proof.get("result_dispositions") == [
            "ACCEPTED", "HUMAN_REVIEW_REQUIRED", "REJECTED"
        ]
        and [value is not None for value in bounded_proof.get("human_review_request_ids", [])]
        == [False, True, False]
        and emblematic_proof.get("status") == "PASS"
        and emblematic_proof.get("profile_count") == 4
        and emblematic_proof.get("scenario_count") == 16
        and evidence_proof.get("status") == "PASS"
        and evidence_proof.get("profile_count") == 4
        and evidence_proof.get("scenario_count") == 16
        and persistence_proof.get("status") == "PASS"
        and persistence_proof.get("scenario_count") == 10
        and persistent_interrupted.get("status") == "INTERRUPTED"
        and persistent_interrupted.get("stage") == "PLAN_READY"
        and persistent_final.get("status") == "COMPLETED"
        and persistent_final.get("stage") == "GOVERNANCE_COMPLETED"
        and persistent_final.get("journal_verification", {}).get("artifact_count") == 5
        and persistent_final.get("journal_verification", {}).get("event_count") == 6
        and controlled_plan.get("stage") == "PLAN_READY"
        and controlled_hive.get("stage") == "HIVE_COMPLETED"
        and controlled_final.get("stage") == "GOVERNANCE_COMPLETED"
        and controlled_final.get("human_approval", {}).get("reviewer_id")
        == "LOCAL-PLATFORM-DEMO-REVIEWER"
    )
    if args.check:
        print(
            "AXIOM_PLATFORM_DEMO=%s legacy=%s legacy_content=%s legacy_governance=%s "
            "planner=%s elite=%s prompt=%s planner_agent=%s hive=%s hive_plan_bound=%s "
            "hive_decision=%s governance=%s specialist=%s specialist_validation=%s "
            "specialist_governance=%s specialist_execution=%s audit_chain=%s "
            "bounded_execution=%s emblematic=%s emblematic_profiles=%s emblematic_scenarios=%s "
            "evidence_v0_2=%s evidence_profiles=%s evidence_scenarios=%s "
            "resilience=%s resilience_scenarios=%s "
            "persistence=%s resume_stage=%s resume_events=%s mission_control=%s approval_bound=%s"
            % (
                "PASS" if valid else "FAIL",
                legacy.get("runtime_status"),
                legacy_payload.get("content_decision"),
                legacy_payload.get("governance_decision"),
                planner.get("status"),
                (planner.get("elite_assessment") or {}).get("status"),
                (planner.get("prompt_packet") or {}).get("status"),
                (planner.get("agent_core") or {}).get("status"),
                hive.get("status"),
                str(governed_hive.get("integrity", {}).get("hive_plan_bound")).lower(),
                (hive.get("final_briefing") or {}).get("decision"),
                governance.get("decision"),
                specialist.get("status"),
                specialist.get("artifacts", {}).get("validation_report", {}).get("status"),
                specialist.get("artifacts", {}).get("governance_decision", {}).get("decision"),
                specialist.get("artifacts", {}).get("frozen_specialist", {}).get("execution_authorization"),
                str(specialist.get("audit", {}).get("chain_verified")).lower(),
                ",".join(bounded_proof.get("decisions", [])),
                emblematic_proof.get("status"),
                emblematic_proof.get("profile_count"),
                emblematic_proof.get("scenario_count"),
                evidence_proof.get("status"),
                evidence_proof.get("profile_count"),
                evidence_proof.get("scenario_count"),
                persistence_proof.get("status"),
                persistence_proof.get("scenario_count"),
                persistent_final.get("status"),
                persistent_final.get("stage"),
                persistent_final.get("journal_verification", {}).get("event_count"),
                controlled_final.get("stage"),
                str(
                    controlled_final.get("human_approval", {}).get("plan_id")
                    == controlled_final.get("planner", {}).get("plan_id")
                ).lower(),
            )
        )
    else:
        print(json.dumps(
            {
                "legacy_chain": legacy,
                "governed_hive": governed_hive,
                "specialist_factory": specialist,
                "bounded_execution_proof": bounded_proof,
                "emblematic_mission_proof": emblematic_proof,
                "file_backed_evidence_proof_v0_2": evidence_proof,
                "persistence_resilience_proof_v0_2": persistence_proof,
                "persistent_interruption": persistent_interrupted,
                "persistent_resume": persistent_final,
                "mission_control": {
                    "planned": controlled_plan,
                    "hive": controlled_hive,
                    "final": controlled_final,
                },
            },
            ensure_ascii=False, indent=2, sort_keys=True,
        ))
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
