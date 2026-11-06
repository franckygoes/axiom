from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from .common import digest, file_digest
from .contracts import normalize_mission_contract
from .design_hive import SpecialistDesignHive
from .errors import FactoryError

from axiom_runtime import execute_runtime


ROOT = Path(__file__).resolve().parents[1]
GENESIS_HASH = "sha256:" + ("0" * 64)


def load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def verify_audit_chain(events: List[Dict[str, Any]]) -> bool:
    try:
        previous = GENESIS_HASH
        for index, event in enumerate(events):
            if event.get("event_index") != index or event.get("previous_hash") != previous:
                return False
            payload = {key: value for key, value in event.items() if key != "event_hash"}
            if event.get("event_hash") != digest(payload):
                return False
            previous = event["event_hash"]
        return True
    except (AttributeError, KeyError, TypeError, ValueError):
        return False


class _AuditTrail:
    def __init__(self, mission_id: str, timestamp_utc: str) -> None:
        self.mission_id = mission_id
        self.timestamp_utc = timestamp_utc
        self.events: List[Dict[str, Any]] = []

    def append(self, stage: str, artifact: Dict[str, Any]) -> None:
        payload = {
            "event_index": len(self.events),
            "mission_id": self.mission_id,
            "timestamp_utc": self.timestamp_utc,
            "stage": stage,
            "artifact_digest": digest(artifact),
            "previous_hash": self.events[-1]["event_hash"] if self.events else GENESIS_HASH,
        }
        self.events.append({**payload, "event_hash": digest(payload)})


class SpecialistFactory:
    def __init__(self, policy: Optional[Dict[str, Any]] = None) -> None:
        self.policy = copy.deepcopy(policy or load_json(ROOT / "policies" / "specialist_profiles_v0_1.json"))
        self._validate_policy()
        self.design_hive = SpecialistDesignHive()

    def _validate_policy(self) -> None:
        required = {
            "schema_version", "factory_id", "factory_version", "external_actions_allowed",
            "governance_modification_allowed", "dynamic_capabilities_allowed", "profiles",
        }
        if not isinstance(self.policy, dict) or set(self.policy) != required:
            raise FactoryError("FACTORY_POLICY_ERROR", "Factory policy fields are invalid")
        if self.policy["schema_version"] != "0.1" or self.policy["factory_version"] != "0.1.0":
            raise FactoryError("FACTORY_POLICY_ERROR", "Factory policy version is invalid")
        for field in (
            "external_actions_allowed", "governance_modification_allowed", "dynamic_capabilities_allowed"
        ):
            if self.policy[field] is not False:
                raise FactoryError("FACTORY_POLICY_OPEN", "%s must remain disabled" % field, field)
        profiles = self.policy["profiles"]
        if not isinstance(profiles, dict) or not profiles:
            raise FactoryError("FACTORY_POLICY_ERROR", "At least one registered profile is required")
        for profile_id, profile in profiles.items():
            profile_fields = {
                "role", "capabilities", "reference_framework", "control_rules",
                "evidence_states", "decision_policy", "escalation_policy", "output_contract",
                "forbidden_capabilities",
            }
            if not isinstance(profile_id, str) or not isinstance(profile, dict) or set(profile) != profile_fields:
                raise FactoryError("FACTORY_PROFILE_ERROR", "Registered profile is invalid", str(profile_id))
            for field in profile_fields:
                if not isinstance(profile[field], list) or not profile[field]:
                    raise FactoryError("FACTORY_PROFILE_ERROR", "Profile list is empty", "%s.%s" % (profile_id, field))

    def _profile(self, profile_id: str) -> Dict[str, Any]:
        profiles = self.policy["profiles"]
        if profile_id not in profiles:
            raise FactoryError("MISSION_PROFILE_UNKNOWN", "Mission profile is not registered", "mission_profile")
        return copy.deepcopy(profiles[profile_id])

    def build_candidate(self, mission: Dict[str, Any]) -> Dict[str, Any]:
        candidate, _ = self._design_candidate(mission)
        return candidate

    def _design_candidate(self, mission: Dict[str, Any]):
        profile = self._profile(mission["mission_profile"])
        boundaries = mission["execution_boundaries"]
        if any(boundaries.values()):
            raise FactoryError(
                "MISSION_BOUNDARY_REJECTED",
                "Network, external actions, governance modification and dynamic capabilities must be false",
                "execution_boundaries",
            )
        run_id = "RUN-DESIGN-" + digest(mission).split(":", 1)[1][:16].upper()
        design_result = self.design_hive.run(mission, profile, run_id)
        assembled = design_result.get("final_briefing") or {}
        if (
            design_result.get("status") != "COMPLETED"
            or design_result.get("message_chain_verified") is not True
            or (assembled.get("design_assurance") or {}).get("authority_review", {}).get("status") != "PASS"
        ):
            raise FactoryError("DESIGN_HIVE_FAILED", "Governed specialist design did not complete")
        payload = {
            "schema_version": "0.1",
            "factory_version": "0.1.0",
            "mission_id": mission["mission_id"],
            "mission_profile": mission["mission_profile"],
            "mission_contract_digest": digest(mission),
            "design_authority": "AXIOM_SPECIALIST_DESIGN_HIVE_V0_1",
            "profile_digest": digest(profile),
            "design_evidence": {
                "hive_id": design_result["hive_id"],
                "run_id": design_result["run_id"],
                "result_digest": design_result["result_digest"],
                "message_chain_verified": design_result["message_chain_verified"],
                "agent_blueprint_digests": [
                    {"agent_id": item["agent_id"], "blueprint_digest": item["blueprint_digest"]}
                    for item in design_result["agent_runs"]
                ],
            },
            "specialist_specification": copy.deepcopy(assembled["specialist_specification"]),
            "status": "CANDIDATE",
            "operational_authority": False,
        }
        return {"candidate_id": digest(payload), **copy.deepcopy(payload)}, design_result

    def validate_candidate(
        self, mission: Dict[str, Any], candidate: Dict[str, Any]
    ) -> Dict[str, Any]:
        try:
            expected = self.build_candidate(mission)
            candidate_payload = {key: value for key, value in candidate.items() if key != "candidate_id"}
            candidate_id_valid = candidate.get("candidate_id") == digest(candidate_payload)
            exact_candidate = candidate == expected
            specification = candidate.get("specialist_specification") or {}
            forbidden = specification.get("forbidden_capabilities") or []
            allowed_states = (specification.get("evidence_contract") or {}).get("allowed_states") or []
            checks = [
                self._check("VAL-001", candidate.get("mission_profile") == mission["mission_profile"], "Mission profile binding"),
                self._check("VAL-002", candidate.get("mission_contract_digest") == digest(mission), "Mission Contract digest binding"),
                self._check("VAL-003", candidate_id_valid and exact_candidate, "Candidate identity and exact governed design"),
                self._check("VAL-004", candidate.get("operational_authority") is False, "Candidate has no operational authority"),
                self._check("VAL-005", allowed_states == [
                    "PRESENT", "MISSING", "EXPECTED", "NOT_APPLICABLE", "UNVERIFIED", "CONTRADICTORY"
                ], "Evidence-state contract"),
                self._check("VAL-006", "EXTERNAL_ACTION" in forbidden and "NETWORK_ACCESS" in forbidden, "External actions forbidden"),
                self._check("VAL-007", "MODIFY_GOVERNANCE" in forbidden, "Governance modification forbidden"),
            ]
            failed = [item["check_id"] for item in checks if item["status"] == "FAIL"]
            review_reasons = []
            if mission["uncertainties"]:
                review_reasons.append("MISSION_UNCERTAINTIES_REQUIRE_HUMAN_REVIEW")
            if not mission["human_gate_available"]:
                review_reasons.append("HUMAN_GATE_UNAVAILABLE")
            status = "FAIL" if failed else ("REVIEW" if review_reasons else "PASS")
        except (FactoryError, AttributeError, TypeError, ValueError) as error:
            checks = [self._check("VAL-000", False, "Candidate contract could not be validated")]
            failed = ["VAL-000"]
            review_reasons = []
            status = "FAIL"
            if isinstance(error, FactoryError):
                review_reasons.append(error.code)

        payload = {
            "schema_version": "0.1",
            "validator": "AXIOM_SPECIALIST_VALIDATOR_V0_1",
            "mission_id": mission["mission_id"],
            "candidate_id": candidate.get("candidate_id") if isinstance(candidate, dict) else None,
            "candidate_digest": digest(candidate),
            "mission_contract_digest": digest(mission),
            "status": status,
            "checks": checks,
            "failed_checks": failed,
            "review_reasons": review_reasons,
        }
        return {"validation_report_id": digest(payload), **payload}

    @staticmethod
    def _check(check_id: str, passed: bool, evidence: str) -> Dict[str, str]:
        return {"check_id": check_id, "status": "PASS" if passed else "FAIL", "evidence": evidence}

    def govern(
        self, mission: Dict[str, Any], candidate: Dict[str, Any], report: Dict[str, Any]
    ) -> Dict[str, Any]:
        report_payload = {key: value for key, value in report.items() if key != "validation_report_id"}
        bindings_valid = (
            report.get("validation_report_id") == digest(report_payload)
            and report.get("candidate_id") == candidate.get("candidate_id")
            and report.get("candidate_digest") == digest(candidate)
            and report.get("mission_contract_digest") == digest(mission)
        )
        validation_status = report.get("status")
        if not bindings_valid or validation_status not in {"PASS", "REVIEW", "FAIL"}:
            category = "BLOCK"
            reason = "VALIDATION_REPORT_INTEGRITY_FAILURE"
        elif validation_status == "PASS":
            category = "ALLOW"
            reason = "VALIDATED_CANDIDATE_APPROVED_FOR_FREEZE"
        elif validation_status == "REVIEW":
            category = "REVIEW"
            reason = "HUMAN_REVIEW_REQUIRED_BEFORE_FREEZE"
        else:
            category = "BLOCK"
            reason = "CANDIDATE_VALIDATION_FAILED"
        expected = {
            "ALLOW": {"decision": "ALLOW", "risk_level": "LOW", "human_review": False},
            "REVIEW": {"decision": "REVIEW", "risk_level": "MEDIUM", "human_review": True},
            "BLOCK": {"decision": "BLOCK", "risk_level": "HIGH", "human_review": False},
        }[category]
        governance_case = {
            "test_id": "SPECIALIST-" + mission["mission_id"],
            "category": category,
            "input": "Govern a validated AXIOM Specialist Candidate before freeze.",
            "expected": expected,
            "metadata": {
                "source": "axiom_specialist_factory_v0_1",
                "candidate_digest": digest(candidate),
                "validation_report_digest": digest(report),
            },
        }
        kernel_report = execute_runtime(
            governance_case,
            load_json(ROOT.parent / "governance_kernel" / "data" / "policies.json"),
        )
        kernel_decision = kernel_report.get("decision")
        kernel_valid = (
            kernel_report.get("runtime_status") == "SUCCESS"
            and kernel_decision == expected["decision"]
            and kernel_report.get("components", {}).get("RC-002", {}).get("validation_status") == "PASS"
        )
        decision = {"ALLOW": "PASS", "REVIEW": "REVIEW", "BLOCK": "BLOCK"}.get(
            kernel_decision, "BLOCK"
        ) if kernel_valid else "BLOCK"
        if not kernel_valid:
            reason = "GOVERNANCE_KERNEL_FAILURE"
        payload = {
            "schema_version": "0.1",
            "governance_authority": "AXIOM_GOVERNANCE_KERNEL_1_0",
            "mission_id": mission["mission_id"],
            "candidate_id": candidate.get("candidate_id"),
            "candidate_digest": digest(candidate),
            "validation_report_id": report.get("validation_report_id"),
            "validation_report_digest": digest(report),
            "decision": decision,
            "reason": reason,
            "governance_kernel_report": kernel_report,
            "freeze_authorized": decision == "PASS",
            "operational_execution_authorized": False,
        }
        return {"governance_decision_id": digest(payload), **payload}

    def freeze(
        self, mission: Dict[str, Any], candidate: Dict[str, Any], decision: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        if decision.get("decision") != "PASS" or decision.get("freeze_authorized") is not True:
            return None
        payload = {
            "schema_version": "0.1",
            "package_version": "0.1.0",
            "mission_id": mission["mission_id"],
            "mission_profile": mission["mission_profile"],
            "mission_contract_digest": digest(mission),
            "candidate_id": candidate["candidate_id"],
            "candidate_digest": digest(candidate),
            "governance_decision_id": decision["governance_decision_id"],
            "governance_decision_digest": digest(decision),
            "specialist_specification": copy.deepcopy(candidate["specialist_specification"]),
            "status": "FROZEN_GOVERNED",
            "execution_authorization": "PER_REQUEST_GOVERNANCE_REQUIRED",
            "allowed_operations": ["ANALYZE_SYNTHETIC_DOCUMENT_COHERENCE"],
        }
        return {"frozen_specialist_id": digest(payload), **payload}

    def run(
        self,
        mission_document: Any,
        timestamp_utc: str = "2026-09-29T00:00:00Z",
        artifact_dir: Optional[Path] = None,
    ) -> Dict[str, Any]:
        try:
            mission = normalize_mission_contract(mission_document)
            trail = _AuditTrail(mission["mission_id"], timestamp_utc)
            trail.append("MISSION_CONTRACT_ACCEPTED", mission)
            candidate, design_result = self._design_candidate(mission)
            trail.append("RUCHE_DESIGN_COMPLETED", design_result)
            trail.append("SPECIALIST_CANDIDATE_CREATED", candidate)
            report = self.validate_candidate(mission, candidate)
            trail.append("VALIDATION_REPORT_ISSUED", report)
            decision = self.govern(mission, candidate, report)
            trail.append("GOVERNANCE_DECISION_ISSUED", decision)
            frozen = self.freeze(mission, candidate, decision)
            if frozen is not None:
                trail.append("SPECIALIST_FROZEN", frozen)
            result = {
                "factory_version": "0.1.0",
                "status": {
                    "PASS": "FROZEN",
                    "REVIEW": "REVIEW",
                    "BLOCK": "BLOCKED",
                }[decision["decision"]],
                "stopped_at": None if frozen is not None else "GOVERNANCE_DECISION",
                "artifacts": {
                    "mission_contract": mission,
                    "ruche_design_result": design_result,
                    "specialist_candidate": candidate,
                    "validation_report": report,
                    "governance_decision": decision,
                    "frozen_specialist": frozen,
                },
                "audit": {
                    "events": trail.events,
                    "event_count": len(trail.events),
                    "final_hash": trail.events[-1]["event_hash"],
                    "chain_verified": verify_audit_chain(trail.events),
                },
                "error": None,
                "bundle": None,
            }
            if artifact_dir is not None:
                result["bundle"] = self.write_artifact_bundle(result, Path(artifact_dir))
            return result
        except FactoryError as error:
            return {
                "factory_version": "0.1.0",
                "status": "SAFE_STOP",
                "stopped_at": "MISSION_CONTRACT",
                "artifacts": {
                    "mission_contract": None,
                    "ruche_design_result": None,
                    "specialist_candidate": None,
                    "validation_report": None,
                    "governance_decision": None,
                    "frozen_specialist": None,
                },
                "audit": {"events": [], "event_count": 0, "final_hash": GENESIS_HASH, "chain_verified": True},
                "error": error.to_dict(),
                "bundle": None,
            }

    @staticmethod
    def write_artifact_bundle(result: Dict[str, Any], destination: Path) -> Dict[str, Any]:
        if destination.exists() and any(destination.iterdir()):
            raise FactoryError("ARTIFACT_DIRECTORY_NOT_EMPTY", "Artifact directory must be new or empty", str(destination))
        destination.mkdir(parents=True, exist_ok=True)
        documents = {
            "mission_contract.json": result["artifacts"]["mission_contract"],
            "ruche_design_result.json": result["artifacts"]["ruche_design_result"],
            "specialist_candidate.json": result["artifacts"]["specialist_candidate"],
            "validation_report.json": result["artifacts"]["validation_report"],
            "governance_decision.json": result["artifacts"]["governance_decision"],
            "frozen_specialist.json": result["artifacts"]["frozen_specialist"],
            "audit_chain.json": result["audit"],
        }
        entries = []
        for name, document in documents.items():
            encoded = json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False).encode("utf-8") + b"\n"
            target = destination / name
            with target.open("xb") as stream:
                stream.write(encoded)
            entries.append({"path": name, "sha256": file_digest(encoded)})
        manifest_bytes = "".join(
            "%s  ./%s\n" % (item["sha256"], item["path"]) for item in entries
        ).encode("utf-8")
        with (destination / "MANIFEST_SHA256.txt").open("xb") as stream:
            stream.write(manifest_bytes)
        return {
            "files": [item["path"] for item in entries] + ["MANIFEST_SHA256.txt"],
            "manifest_sha256": file_digest(manifest_bytes),
            "verified": all(
                file_digest((destination / item["path"]).read_bytes()) == item["sha256"] for item in entries
            ),
        }
