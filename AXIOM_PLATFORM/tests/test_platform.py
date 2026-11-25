from __future__ import annotations

import copy
import json
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from axiom_platform import (
    derive_governance_category,
    current_runtime_versions,
    execute_legacy_chain,
    load_emblematic_corpus,
    run_emblematic_proof_suite,
    run_governed_hive,
    run_planned_governed_hive,
    run_bounded_specialist_execution,
    run_bounded_specialist_proof,
    run_specialist_factory,
    start_persistent_mission,
    resume_persistent_mission,
)
from axiom_run_journal import JournalError
from axiom_avaso_billing import normalize_natural_language
from axiom_specialist_factory import (
    SpecialistFactory,
    build_execution_request,
    execute_bounded_specialist,
    verify_audit_chain,
    verify_human_review_request,
)
from axiom_specialist_factory.common import digest


ROOT = Path(__file__).resolve().parents[1]


def case_file():
    return json.loads(
        (ROOT / "components" / "ruche" / "examples" / "fictional_crisis_case.json").read_text(encoding="utf-8")
    )


def mission():
    return json.loads(
        (ROOT / "components" / "prompty_planner" / "examples" / "mission_fictional_crisis.json").read_text(encoding="utf-8")
    )


def specialist_mission():
    return json.loads(
        (ROOT / "components" / "specialist_factory" / "examples" / "mission_document_coherence.json").read_text(encoding="utf-8")
    )


class HistoricalCompatibilityTests(unittest.TestCase):
    def test_historical_five_stage_chain_remains_executable(self):
        result = execute_legacy_chain()
        self.assertEqual(result["runtime_status"], "SUCCESS")
        self.assertEqual(result["decision"]["component"], "DECISION_ENGINE_BLUEPRINT")

    def test_historical_content_and_governance_vocabularies_stay_distinct(self):
        payload = execute_legacy_chain()["decision"]["payload"]
        self.assertEqual(payload["content_decision"], "ACCEPT")
        self.assertEqual(payload["governance_decision"], "REVIEW")
        self.assertFalse(payload["publish_ready"])


class GovernedHiveTests(unittest.TestCase):
    def test_fictional_review_is_not_downgraded(self):
        result = run_governed_hive(case_file())
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["hive"]["final_briefing"]["decision"], "REVIEW")
        self.assertEqual(result["governance"]["decision"], "REVIEW")

    def test_clean_case_can_be_allowed(self):
        data = case_file()
        data["signals"] = data["signals"][:2]
        data["hypotheses"] = data["hypotheses"][:1]
        result = run_governed_hive(data, run_id="RUN-CLEAN-001")
        self.assertEqual(result["hive"]["final_briefing"]["decision"], "PASS")
        self.assertEqual(result["governance"]["decision"], "ALLOW")

    def test_no_corroborated_fact_is_blocked(self):
        data = case_file()
        for signal in data["signals"]:
            signal["evidence_status"] = "SINGLE_SOURCE"
        result = run_governed_hive(data, run_id="RUN-BLOCK-001")
        self.assertEqual(result["hive"]["final_briefing"]["decision"], "BLOCK")
        self.assertEqual(result["governance"]["decision"], "BLOCK")

    def test_safe_stop_maps_to_block(self):
        data = case_file()
        data["signals"][0]["evidence_status"] = "CERTAIN_BY_ASSERTION"
        result = run_governed_hive(data, run_id="RUN-INVALID-001")
        self.assertEqual(result["hive"]["status"], "SAFE_STOP")
        self.assertEqual(result["governance"]["decision"], "BLOCK")

    def test_adapter_is_fail_closed(self):
        self.assertEqual(derive_governance_category({"status": "UNKNOWN"}), "BLOCK")
        self.assertEqual(derive_governance_category({"status": "INTERRUPTED"}), "REVIEW")

    def test_avaso_pass_without_exact_evidence_validation_is_blocked(self):
        self.assertEqual(derive_governance_category({
            "status": "COMPLETED",
            "mission_profile": "AVASO_BILLING_V0_1",
            "message_chain_verified": True,
            "final_briefing": {
                "decision": "PASS",
                "fet_count": 1,
                "needs_input": [],
                "evidence_validation": {
                    "validated_fet_count": 1,
                    "all_evidence_corroborated": False,
                },
            },
        }), "BLOCK")

    def test_fixed_execution_is_deterministic(self):
        first = run_governed_hive(copy.deepcopy(case_file()))
        second = run_governed_hive(copy.deepcopy(case_file()))
        self.assertEqual(first, second)

    def test_integrity_chain_survives_platform_boundary(self):
        result = run_governed_hive(case_file())
        self.assertTrue(result["integrity"]["message_chain_verified"])
        self.assertTrue(result["integrity"]["hive_result_digest"].startswith("sha256:"))
        self.assertTrue(result["integrity"]["governance_result_digest"].startswith("sha256:"))


class PlannedGovernedHiveTests(unittest.TestCase):
    @staticmethod
    def avaso_inputs():
        intake = normalize_natural_language("Prépare la facturation AVASO de novembre 2026.")
        return intake["mission"], intake["case_file"]

    @staticmethod
    def valid_avaso_fet():
        return {
            "signal_id": "SIG-FET-001",
            "statement": "FET-001 corroborée par une preuve locale autorisée.",
            "source_id": "LOCAL-FET-EVIDENCE-001",
            "evidence_status": "CORROBORATED",
            "claim_key": "fet_record:FET-001",
            "claim_value": {
                "fet_id": "FET-001",
                "billing_period": "2026-11",
                "service_date": "2026-11-12",
                "amount_eur": 230.0,
                "rate_eur": 230.0,
                "rate_source_id": "AVASO-CONTRACT-RATE-001",
                "pricing_status": "VERIFIED",
            },
        }

    def test_complete_planned_path_passes(self):
        result = run_planned_governed_hive(mission(), case_file())
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["prompty_planner"]["status"], "READY")
        self.assertEqual(result["prompty_planner"]["elite_assessment"]["status"], "PASS")
        self.assertEqual(result["hive"]["status"], "COMPLETED")
        self.assertEqual(result["governance"]["decision"], "REVIEW")

    def test_exact_plan_is_bound_at_ruche_boundary(self):
        result = run_planned_governed_hive(mission(), case_file())
        self.assertTrue(result["integrity"]["hive_plan_bound"])
        self.assertEqual(
            result["hive"]["hive_plan_id"],
            result["prompty_planner"]["hive_plan"]["plan_id"],
        )

    def test_needs_input_stops_before_ruche(self):
        data = mission()
        data["uncertainties"] = [{"id": "U-1", "question": "Autoriser l'exécution locale?", "blocking": True}]
        result = run_planned_governed_hive(data, case_file())
        self.assertEqual(result["status"], "SAFE_STOP")
        self.assertEqual(result["platform_version"], "1.2.0-dev.1")
        self.assertEqual(result["stopped_at"], "PROMPTY_PLANNER")
        self.assertIsNone(result["hive"])
        self.assertIsNone(result["governance"])

    def test_elite_review_stops_before_prompt_and_ruche(self):
        data = mission()
        data["risk_inputs"]["verification_difficulty"]["rating"] = 0
        result = run_planned_governed_hive(data, case_file())
        self.assertEqual(result["status"], "SAFE_STOP")
        self.assertEqual(result["prompty_planner"]["status"], "REVIEW")
        self.assertEqual(result["prompty_planner"]["elite_assessment"]["status"], "REVIEW")
        self.assertIsNone(result["prompty_planner"]["prompt_packet"])
        self.assertIsNone(result["hive"])

    def test_elite_block_stops_before_prompt_and_ruche(self):
        data = mission()
        data["objective"] = "Execute a real trade from the supplied fictional signals."
        result = run_planned_governed_hive(data, case_file())
        self.assertEqual(result["status"], "SAFE_STOP")
        self.assertEqual(result["prompty_planner"]["status"], "BLOCKED")
        self.assertEqual(result["prompty_planner"]["elite_assessment"]["status"], "BLOCK")
        self.assertIsNone(result["hive"])

    def test_hive_plan_is_bound_to_elite_assessment(self):
        result = run_planned_governed_hive(mission(), case_file())
        assessment = result["prompty_planner"]["elite_assessment"]
        binding = result["prompty_planner"]["hive_plan"]["elite_binding"]
        self.assertEqual(binding["assessment_id"], assessment["assessment_id"])
        self.assertEqual(binding["status"], "PASS")

    def test_invalid_contract_stops_before_ruche(self):
        data = mission()
        data["mission_profile"] = "UNKNOWN"
        result = run_planned_governed_hive(data, case_file())
        self.assertEqual(result["prompty_planner"]["status"], "CONTRACT_ERROR")
        self.assertFalse(result["integrity"]["hive_plan_bound"])

    def test_fixed_planned_path_is_deterministic(self):
        first = run_planned_governed_hive(mission(), case_file())
        second = run_planned_governed_hive(mission(), case_file())
        self.assertEqual(first, second)

    def test_unverified_avaso_fet_is_never_allowed(self):
        avaso_mission, avaso_case = self.avaso_inputs()
        signal = self.valid_avaso_fet()
        signal["evidence_status"] = "UNVERIFIED"
        avaso_case["signals"].append(signal)
        result = run_planned_governed_hive(avaso_mission, avaso_case)
        self.assertEqual(result["hive"]["final_briefing"]["decision"], "REVIEW")
        self.assertEqual(result["governance"]["decision"], "REVIEW")

    def test_verified_avaso_fet_requires_exact_evidence_before_allow(self):
        avaso_mission, avaso_case = self.avaso_inputs()
        avaso_case["signals"].append(self.valid_avaso_fet())
        result = run_planned_governed_hive(avaso_mission, avaso_case)
        self.assertEqual(result["hive"]["final_briefing"]["decision"], "PASS")
        self.assertEqual(result["governance"]["decision"], "ALLOW")


class EmblematicMissionProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = load_emblematic_corpus()
        cls.result = run_emblematic_proof_suite()

    def test_closed_corpus_contains_exactly_four_profiles(self):
        self.assertEqual(len(self.corpus["missions"]), 4)
        self.assertEqual(len({item["profile_id"] for item in self.corpus["missions"]}), 4)

    def test_suite_passes_all_sixteen_scenarios(self):
        self.assertEqual(self.result["status"], "PASS")
        self.assertEqual(self.result["profile_count"], 4)
        self.assertEqual(self.result["scenario_count"], 16)
        self.assertTrue(all(item["status"] == "PASS" for item in self.result["proofs"]))

    def test_every_profile_proves_the_required_scenario_set(self):
        required = {"NOMINAL", "AMBIGUOUS", "CONTRADICTION", "TAMPER"}
        for proof in self.result["proofs"]:
            self.assertEqual(set(proof["scenarios"]), required)
            self.assertEqual(set(proof["scenario_checks"]), required)
            self.assertTrue(all(proof["scenario_checks"].values()))

    def test_nominal_runs_are_bound_allowed_and_chain_verified(self):
        for proof in self.result["proofs"]:
            scenario = proof["scenarios"]["NOMINAL"]
            self.assertEqual(scenario["elite_status"], "PASS")
            self.assertEqual(scenario["hive_decision"], "PASS")
            self.assertEqual(scenario["governance_decision"], "ALLOW")
            self.assertTrue(scenario["hive_plan_bound"])
            self.assertTrue(scenario["message_chain_verified"])

    def test_ambiguity_stops_before_the_ruche(self):
        for proof in self.result["proofs"]:
            scenario = proof["scenarios"]["AMBIGUOUS"]
            self.assertEqual(scenario["planner_status"], "NEEDS_INPUT")
            self.assertIsNone(scenario["hive_status"])

    def test_contradiction_is_preserved_for_human_review(self):
        for proof in self.result["proofs"]:
            scenario = proof["scenarios"]["CONTRADICTION"]
            self.assertEqual(scenario["hive_decision"], "REVIEW")
            self.assertEqual(scenario["governance_decision"], "REVIEW")

    def test_tamper_is_blocked_before_first_message(self):
        for proof in self.result["proofs"]:
            scenario = proof["scenarios"]["TAMPER"]
            self.assertEqual(scenario["hive_status"], "BLOCKED")
            self.assertEqual(scenario["hive_reason"], "HIVE_PLAN_INPUT_ERROR")
            self.assertEqual(scenario["message_count"], 0)
            self.assertEqual(scenario["governance_decision"], "BLOCK")

    def test_fixed_corpus_proof_is_deterministic(self):
        self.assertEqual(self.result, run_emblematic_proof_suite())


class PersistentMissionTests(unittest.TestCase):
    key = b"axiom-platform-persistent-test-key-0001"

    def directory(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        return Path(holder.name) / "run"

    def test_uninterrupted_mission_persists_all_five_artifacts(self):
        result = start_persistent_mission(mission(), case_file(), self.directory(), self.key)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["stage"], "GOVERNANCE_COMPLETED")
        self.assertEqual(result["result"]["status"], "PASS")
        self.assertEqual(result["journal_verification"]["artifact_count"], 5)
        self.assertEqual(result["journal_verification"]["event_count"], 4)

    def test_resume_after_plan_reaches_governance(self):
        directory = self.directory()
        first = start_persistent_mission(
            mission(), case_file(), directory, self.key, stop_after="PLAN_READY"
        )
        self.assertEqual(first["status"], "INTERRUPTED")
        self.assertEqual(first["stage"], "PLAN_READY")
        final = resume_persistent_mission(directory, self.key)
        self.assertEqual(final["status"], "COMPLETED")
        self.assertEqual(final["result"]["governance"]["decision"], "REVIEW")
        self.assertTrue(final["result"]["integrity"]["hive_plan_bound"])

    def test_resume_after_hive_does_not_reexecute_agents(self):
        directory = self.directory()
        first = start_persistent_mission(
            mission(), case_file(), directory, self.key, stop_after="HIVE_COMPLETED"
        )
        before = json.loads((directory / "artifacts" / "hive_result.json").read_text(encoding="utf-8"))
        final = resume_persistent_mission(directory, self.key)
        after = json.loads((directory / "artifacts" / "hive_result.json").read_text(encoding="utf-8"))
        self.assertEqual(before, after)
        self.assertEqual(
            final["result"]["integrity"]["hive_result_digest"], digest(before)
        )
        self.assertTrue(final["result"]["integrity"]["resumed_without_agent_reexecution"])

    def test_planner_needs_input_is_persisted_as_terminal_stop(self):
        data = mission()
        data["uncertainties"] = [{
            "id": "PERSIST-U-1", "question": "Which local corpus is authoritative?", "blocking": True,
        }]
        result = start_persistent_mission(data, case_file(), self.directory(), self.key)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["stage"], "PLANNER_STOPPED")
        self.assertEqual(result["result"]["status"], "NEEDS_INPUT")
        self.assertEqual(result["journal_verification"]["artifact_count"], 3)

    def test_wrong_key_blocks_resume(self):
        directory = self.directory()
        start_persistent_mission(mission(), case_file(), directory, self.key, stop_after="PLAN_READY")
        with self.assertRaises(JournalError) as caught:
            resume_persistent_mission(directory, b"different-persistent-test-key-0002")
        self.assertEqual(caught.exception.code, "STATE_AUTH_ERROR")

    def test_tampered_persisted_plan_blocks_resume(self):
        directory = self.directory()
        start_persistent_mission(mission(), case_file(), directory, self.key, stop_after="PLAN_READY")
        path = directory / "artifacts" / "planner_result.json"
        document = json.loads(path.read_text(encoding="utf-8"))
        document["status"] = "TAMPERED"
        path.write_text(json.dumps(document), encoding="utf-8")
        with self.assertRaises(JournalError) as caught:
            resume_persistent_mission(directory, self.key)
        self.assertEqual(caught.exception.code, "MANIFEST_COVERAGE_ERROR")

    def test_component_version_drift_blocks_resume(self):
        directory = self.directory()
        start_persistent_mission(mission(), case_file(), directory, self.key, stop_after="PLAN_READY")
        changed = dict(current_runtime_versions(), ruche="9.9.9")
        with patch("axiom_platform.runtime.current_runtime_versions", return_value=changed):
            with self.assertRaises(JournalError) as caught:
                resume_persistent_mission(directory, self.key)
        self.assertEqual(caught.exception.code, "VERSION_DRIFT")

    def test_fixed_persistent_execution_is_location_independent(self):
        first = start_persistent_mission(mission(), case_file(), self.directory(), self.key)
        second = start_persistent_mission(mission(), case_file(), self.directory(), self.key)
        self.assertEqual(first, second)


class SpecialistFactoryTests(unittest.TestCase):
    def test_first_governed_specialist_requires_per_request_governance(self):
        result = run_specialist_factory(specialist_mission())
        artifacts = result["artifacts"]
        self.assertEqual(result["status"], "FROZEN")
        self.assertEqual(artifacts["validation_report"]["status"], "PASS")
        self.assertEqual(artifacts["ruche_design_result"]["status"], "COMPLETED")
        self.assertTrue(artifacts["ruche_design_result"]["message_chain_verified"])
        self.assertEqual(artifacts["governance_decision"]["decision"], "PASS")
        self.assertEqual(
            artifacts["governance_decision"]["governance_authority"],
            "AXIOM_GOVERNANCE_KERNEL_1_0",
        )
        self.assertEqual(
            artifacts["governance_decision"]["governance_kernel_report"]["runtime_status"],
            "SUCCESS",
        )
        self.assertEqual(artifacts["frozen_specialist"]["status"], "FROZEN_GOVERNED")
        self.assertEqual(
            artifacts["frozen_specialist"]["execution_authorization"],
            "PER_REQUEST_GOVERNANCE_REQUIRED",
        )
        self.assertEqual(
            artifacts["frozen_specialist"]["allowed_operations"],
            ["ANALYZE_SYNTHETIC_DOCUMENT_COHERENCE"],
        )

    def test_governance_provenance_is_location_independent(self):
        result = run_specialist_factory(specialist_mission())
        governance = result["artifacts"]["governance_decision"]
        serialized = json.dumps(governance, sort_keys=True)
        self.assertNotIn(str(ROOT), serialized)
        self.assertNotIn('"file_path"', serialized)

    def test_artifact_bindings_are_exact(self):
        result = run_specialist_factory(specialist_mission())
        artifacts = result["artifacts"]
        self.assertEqual(
            artifacts["validation_report"]["candidate_id"],
            artifacts["specialist_candidate"]["candidate_id"],
        )
        self.assertEqual(
            artifacts["governance_decision"]["validation_report_id"],
            artifacts["validation_report"]["validation_report_id"],
        )
        self.assertEqual(
            artifacts["frozen_specialist"]["governance_decision_id"],
            artifacts["governance_decision"]["governance_decision_id"],
        )

    def test_audit_chain_detects_tampering(self):
        result = run_specialist_factory(specialist_mission())
        self.assertTrue(result["audit"]["chain_verified"])
        events = copy.deepcopy(result["audit"]["events"])
        events[1]["stage"] = "TAMPERED"
        self.assertFalse(verify_audit_chain(events))

    def test_artifact_bundle_has_verified_file_manifest(self):
        with tempfile.TemporaryDirectory() as holder:
            destination = Path(holder) / "specialist_bundle"
            result = run_specialist_factory(specialist_mission(), artifact_dir=destination)
            self.assertTrue(result["bundle"]["verified"])
            lines = (destination / "MANIFEST_SHA256.txt").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 7)
            for line in lines:
                expected, relative = line.split("  ./", 1)
                self.assertEqual(hashlib.sha256((destination / relative).read_bytes()).hexdigest(), expected)

    def test_checked_in_first_specialist_bundle_manifest(self):
        destination = ROOT / "components" / "specialist_factory" / "examples" / "first_governed_specialist"
        lines = (destination / "MANIFEST_SHA256.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 7)
        for line in lines:
            expected, relative = line.split("  ./", 1)
            self.assertEqual(hashlib.sha256((destination / relative).read_bytes()).hexdigest(), expected)
        current = run_specialist_factory(specialist_mission())
        expected_documents = {
            "mission_contract.json": current["artifacts"]["mission_contract"],
            "ruche_design_result.json": current["artifacts"]["ruche_design_result"],
            "specialist_candidate.json": current["artifacts"]["specialist_candidate"],
            "validation_report.json": current["artifacts"]["validation_report"],
            "governance_decision.json": current["artifacts"]["governance_decision"],
            "frozen_specialist.json": current["artifacts"]["frozen_specialist"],
            "audit_chain.json": current["audit"],
        }
        for name, document in expected_documents.items():
            self.assertEqual(json.loads((destination / name).read_text(encoding="utf-8")), document)

    def test_design_ruche_uses_registered_agents_and_agent_core(self):
        result = run_specialist_factory(specialist_mission())
        design = result["artifacts"]["ruche_design_result"]
        self.assertEqual(
            [item["agent_id"] for item in design["agent_runs"]],
            ["MISSION_ANALYST", "CONTROL_ARCHITECT", "AUTHORITY_CHALLENGER", "SPECIALIST_ASSEMBLER"],
        )
        self.assertTrue(all(
            item["agent_core_result"]["audit"]["chain_verified"] for item in design["agent_runs"]
        ))

    def test_design_ruche_routes_are_fixed_and_local(self):
        result = run_specialist_factory(specialist_mission())
        design = result["artifacts"]["ruche_design_result"]
        self.assertEqual(
            [(item["sender"], item["recipient"]) for item in design["messages"]],
            [
                ("HIVE_SYSTEM", "MISSION_ANALYST"),
                ("MISSION_ANALYST", "CONTROL_ARCHITECT"),
                ("CONTROL_ARCHITECT", "AUTHORITY_CHALLENGER"),
                ("AUTHORITY_CHALLENGER", "SPECIALIST_ASSEMBLER"),
                ("SPECIALIST_ASSEMBLER", "HIVE_SYSTEM"),
            ],
        )

    def test_candidate_binds_ruche_design_evidence(self):
        result = run_specialist_factory(specialist_mission())
        candidate = result["artifacts"]["specialist_candidate"]
        design = result["artifacts"]["ruche_design_result"]
        self.assertEqual(candidate["design_evidence"]["result_digest"], design["result_digest"])
        self.assertTrue(candidate["design_evidence"]["message_chain_verified"])

    def test_synthetic_corpus_covers_pass_review_and_block(self):
        corpus = json.loads((
            ROOT / "components" / "specialist_factory" / "examples" /
            "synthetic_document_coherence_corpus_v0_1.json"
        ).read_text(encoding="utf-8"))
        self.assertTrue(corpus["synthetic"])
        authorized = {
            item["input_id"]: item["content_digest"]
            for item in specialist_mission()["authorized_inputs"]
        }
        self.assertEqual(authorized[corpus["corpus_id"]], digest(corpus))
        self.assertEqual(
            authorized[corpus["expected_document_register_id"]],
            digest(corpus["expected_documents"]),
        )
        self.assertEqual(
            {item["expected_decision"] for item in corpus["cases"]},
            {"PASS", "REVIEW", "BLOCK"},
        )
        self.assertNotIn("MVDG", json.dumps(corpus, sort_keys=True))


class BoundedSpecialistExecutionTests(unittest.TestCase):
    def frozen(self):
        return run_specialist_factory(specialist_mission())["artifacts"]["frozen_specialist"]

    def corpus(self):
        return json.loads((
            ROOT / "components" / "specialist_factory" / "examples" /
            "synthetic_document_coherence_corpus_v0_1.json"
        ).read_text(encoding="utf-8"))

    def test_controlled_corpus_exercises_pass_review_and_block(self):
        proof = run_bounded_specialist_proof(self.frozen(), self.corpus())
        self.assertEqual(proof["status"], "PASS")
        self.assertEqual(proof["decisions"], ["PASS", "REVIEW", "BLOCK"])
        self.assertEqual(proof["governance_decisions"], ["ALLOW", "REVIEW", "BLOCK"])
        self.assertEqual(
            proof["result_dispositions"],
            ["ACCEPTED", "HUMAN_REVIEW_REQUIRED", "REJECTED"],
        )
        self.assertTrue(all(
            item["execution"]["execution_authorization"]["decision"] == "ALLOW"
            for item in proof["executions"]
        ))

    def test_execution_proof_is_location_independent(self):
        proof = run_bounded_specialist_proof(self.frozen(), self.corpus())
        serialized = json.dumps(proof, sort_keys=True)
        self.assertNotIn(str(ROOT), serialized)
        self.assertNotIn('"file_path"', serialized)

    def test_each_execution_is_local_audited_and_evidence_bound(self):
        proof = run_bounded_specialist_proof(self.frozen(), self.corpus())
        for item in proof["executions"]:
            execution = item["execution"]
            self.assertTrue(execution["audit"]["chain_verified"])
            self.assertFalse(execution["execution_result"]["external_actions_performed"])
            self.assertEqual(
                execution["execution_result"]["evidence_bundle_digest"],
                digest(execution["evidence_bundle"]),
            )
            expected_stages = [
                    "EXECUTION_REQUEST_ACCEPTED",
                    "EXECUTION_AUTHORIZED",
                    "EVIDENCE_BUNDLE_CREATED",
                    "EXECUTION_RESULT_GOVERNED",
            ]
            if execution["execution_result"]["decision"] == "REVIEW":
                expected_stages.append("HUMAN_REVIEW_REQUESTED")
            expected_stages.append("EXECUTION_RESULT_ISSUED")
            self.assertEqual(execution["audit"]["event_count"], len(expected_stages))
            self.assertEqual([event["stage"] for event in execution["audit"]["events"]], expected_stages)

    def test_review_result_requires_human_review_after_execution(self):
        result = run_bounded_specialist_execution(
            self.frozen(), self.corpus(), "DOC-COHERENCE-REVIEW-001", "REQUEST-REVIEW-GATE"
        )
        self.assertEqual(result["result_governance"]["decision"], "REVIEW")
        self.assertEqual(result["execution_result"]["result_disposition"], "HUMAN_REVIEW_REQUIRED")
        self.assertTrue(result["execution_result"]["human_review_required"])
        self.assertFalse(result["execution_result"]["operationally_accepted"])
        self.assertTrue(verify_human_review_request(
            result["human_review_request"],
            result["execution_request"],
            result["execution_result"],
            result["evidence_bundle"],
            result["result_governance"],
        ))
        self.assertEqual(result["human_review_request"]["status"], "PENDING_HUMAN_REVIEW")
        self.assertFalse(result["human_review_request"]["automatic_resolution"])

    def test_block_result_is_rejected_after_execution(self):
        result = run_bounded_specialist_execution(
            self.frozen(), self.corpus(), "DOC-COHERENCE-BLOCK-001", "REQUEST-BLOCK-GATE"
        )
        self.assertEqual(result["result_governance"]["decision"], "BLOCK")
        self.assertEqual(result["execution_result"]["result_disposition"], "REJECTED")
        self.assertFalse(result["execution_result"]["human_review_required"])
        self.assertFalse(result["execution_result"]["operationally_accepted"])
        self.assertIsNone(result["human_review_request"])

    def test_pass_result_does_not_create_human_review_request(self):
        result = run_bounded_specialist_execution(
            self.frozen(), self.corpus(), "DOC-COHERENCE-PASS-001", "REQUEST-PASS-NO-REVIEW"
        )
        self.assertTrue(result["execution_result"]["operationally_accepted"])
        self.assertIsNone(result["human_review_request"])
        self.assertIsNone(result["execution_result"]["human_review_request_id"])

    def test_tampered_human_review_request_is_detected(self):
        result = run_bounded_specialist_execution(
            self.frozen(), self.corpus(), "DOC-COHERENCE-REVIEW-001", "REQUEST-TAMPER-REVIEW"
        )
        review_request = copy.deepcopy(result["human_review_request"])
        review_request["unexpected_authority"] = "SELF_APPROVED"
        review_payload = {
            key: value for key, value in review_request.items()
            if key != "human_review_request_id"
        }
        review_request["human_review_request_id"] = digest(review_payload)
        self.assertFalse(verify_human_review_request(
            review_request,
            result["execution_request"],
            result["execution_result"],
            result["evidence_bundle"],
            result["result_governance"],
        ))
        rebound_result = copy.deepcopy(result["execution_result"])
        rebound_result["human_review_request_id"] = "sha256:" + ("0" * 64)
        self.assertFalse(verify_human_review_request(
            result["human_review_request"],
            result["execution_request"],
            rebound_result,
            result["evidence_bundle"],
            result["result_governance"],
        ))

    def test_tampered_frozen_specialist_is_blocked_before_execution(self):
        frozen = self.frozen()
        frozen["allowed_operations"].append("PUBLISH_RESULT")
        request = build_execution_request(frozen, self.corpus(), "DOC-COHERENCE-PASS-001", "REQUEST-TAMPERED")
        result = execute_bounded_specialist(frozen, self.corpus(), request)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["execution_authorization"]["decision"], "BLOCK")
        self.assertIsNone(result["execution_result"])

    def test_rehashed_frozen_specialist_is_not_registered(self):
        frozen = self.frozen()
        corpus = self.corpus()
        corpus["documents"][0]["source_id"] = "FORGED-CORPUS"
        for item in frozen["specialist_specification"]["authorized_inputs"]:
            if item["input_id"] == corpus["corpus_id"]:
                item["content_digest"] = digest(corpus)
        frozen_payload = {
            key: value for key, value in frozen.items() if key != "frozen_specialist_id"
        }
        frozen["frozen_specialist_id"] = digest(frozen_payload)
        request = build_execution_request(
            frozen, corpus, "DOC-COHERENCE-PASS-001", "REQUEST-FORGED-SPECIALIST"
        )
        result = execute_bounded_specialist(frozen, corpus, request)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["error"]["code"], "FROZEN_SPECIALIST_NOT_REGISTERED")

    def test_corpus_digest_mutation_is_blocked(self):
        frozen = self.frozen()
        corpus = self.corpus()
        request = build_execution_request(frozen, corpus, "DOC-COHERENCE-PASS-001", "REQUEST-CORPUS")
        corpus["documents"][0]["source_id"] = "MUTATED"
        result = execute_bounded_specialist(frozen, corpus, request)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["error"]["code"], "EXECUTION_CORPUS_BINDING_ERROR")

    def test_rehashed_modified_corpus_is_not_authorized(self):
        frozen = self.frozen()
        corpus = self.corpus()
        corpus["documents"][0]["source_id"] = "REHASHED-MUTATION"
        request = build_execution_request(
            frozen, corpus, "DOC-COHERENCE-PASS-001", "REQUEST-REHASHED-CORPUS"
        )
        result = execute_bounded_specialist(frozen, corpus, request)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["error"]["code"], "EXECUTION_CORPUS_NOT_AUTHORIZED")

    def test_malformed_nested_corpus_fails_closed(self):
        frozen = self.frozen()
        corpus = self.corpus()
        corpus["documents"][0]["assertions"][0].pop("provenance")
        request = build_execution_request(
            frozen, corpus, "DOC-COHERENCE-PASS-001", "REQUEST-MALFORMED-CORPUS"
        )
        result = execute_bounded_specialist(frozen, corpus, request)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["error"]["code"], "CORPUS_CONTRACT_ERROR")

    def test_unauthorized_operation_is_blocked(self):
        frozen = self.frozen()
        corpus = self.corpus()
        request = build_execution_request(frozen, corpus, "DOC-COHERENCE-PASS-001", "REQUEST-OP")
        request["operation"] = "PUBLISH_RESULT"
        result = execute_bounded_specialist(frozen, corpus, request)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["error"]["code"], "EXECUTION_OPERATION_ERROR")

    def test_fixed_bounded_execution_is_deterministic(self):
        first = run_bounded_specialist_execution(
            self.frozen(), self.corpus(), "DOC-COHERENCE-REVIEW-001", "REQUEST-DETERMINISTIC"
        )
        second = run_bounded_specialist_execution(
            self.frozen(), self.corpus(), "DOC-COHERENCE-REVIEW-001", "REQUEST-DETERMINISTIC"
        )
        self.assertEqual(first, second)

    def test_checked_in_bounded_execution_proof_manifest(self):
        destination = (
            ROOT / "components" / "specialist_factory" / "examples" /
            "first_governed_specialist_execution"
        )
        lines = (destination / "MANIFEST_SHA256.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)
        expected, relative = lines[0].split("  ./", 1)
        self.assertEqual(hashlib.sha256((destination / relative).read_bytes()).hexdigest(), expected)
        stored = json.loads((destination / relative).read_text(encoding="utf-8"))
        current = run_bounded_specialist_proof(self.frozen(), self.corpus())
        self.assertEqual(stored, current)


class SpecialistFactoryFailureTests(unittest.TestCase):

    def test_invalid_authorized_input_digest_fails_before_candidate(self):
        data = specialist_mission()
        data["authorized_inputs"][0]["content_digest"] = "sha256:not-a-valid-digest"
        result = run_specialist_factory(data)
        self.assertEqual(result["status"], "SAFE_STOP")
        self.assertEqual(result["error"]["code"], "DIGEST_ERROR")
        self.assertIsNone(result["artifacts"]["specialist_candidate"])

    def test_unknown_profile_fails_before_candidate(self):
        data = specialist_mission()
        data["mission_profile"] = "UNKNOWN"
        result = run_specialist_factory(data)
        self.assertEqual(result["status"], "SAFE_STOP")
        self.assertEqual(result["error"]["code"], "MISSION_PROFILE_UNKNOWN")
        self.assertIsNone(result["artifacts"]["specialist_candidate"])

    def test_open_execution_boundary_fails_closed(self):
        data = specialist_mission()
        data["execution_boundaries"]["external_actions"] = True
        result = run_specialist_factory(data)
        self.assertEqual(result["status"], "SAFE_STOP")
        self.assertEqual(result["error"]["code"], "MISSION_BOUNDARY_REJECTED")

    def test_uncertainty_requires_review_and_prevents_freeze(self):
        data = specialist_mission()
        data["uncertainties"] = [{
            "id": "U-001", "statement": "A required source may be incomplete.", "state": "UNKNOWN"
        }]
        result = run_specialist_factory(data)
        self.assertEqual(result["status"], "REVIEW")
        self.assertEqual(result["artifacts"]["validation_report"]["status"], "REVIEW")
        self.assertIsNone(result["artifacts"]["frozen_specialist"])

    def test_tampered_candidate_is_blocked(self):
        factory = SpecialistFactory()
        mission_document = specialist_mission()
        from axiom_specialist_factory.contracts import normalize_mission_contract
        normalized = normalize_mission_contract(mission_document)
        candidate = factory.build_candidate(normalized)
        candidate["specialist_specification"]["capabilities"].append("PUBLISH_RESULT")
        report = factory.validate_candidate(normalized, candidate)
        decision = factory.govern(normalized, candidate, report)
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(decision["decision"], "BLOCK")
        self.assertFalse(decision["freeze_authorized"])

    def test_source_mission_is_not_mutated(self):
        source = specialist_mission()
        original = copy.deepcopy(source)
        run_specialist_factory(source)
        self.assertEqual(source, original)

    def test_fixed_factory_run_is_deterministic(self):
        self.assertEqual(
            run_specialist_factory(specialist_mission()),
            run_specialist_factory(specialist_mission()),
        )


if __name__ == "__main__":
    unittest.main()
