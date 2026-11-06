from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Dict

from axiom_hive import AxiomHive
from axiom_hive.agents import GovernedHiveAgent
from axiom_hive.registry import BlueprintRegistry

from .errors import FactoryError


ROOT = Path(__file__).resolve().parents[1]
DESIGN_KEYS = {
    "HIVE_SYSTEM": b"specialist-design-system-key-001",
    "MISSION_ANALYST": b"specialist-mission-analyst-key-01",
    "CONTROL_ARCHITECT": b"specialist-control-architect-key1",
    "AUTHORITY_CHALLENGER": b"specialist-authority-challenge-01",
    "SPECIALIST_ASSEMBLER": b"specialist-assembler-local-key-01",
}


def _load(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _expected_specification(payload: Dict[str, Any]) -> Dict[str, Any]:
    mission = payload["mission_contract"]
    profile = payload["profile"]
    return {
        "role": copy.deepcopy(profile["role"]),
        "capabilities": copy.deepcopy(profile["capabilities"]),
        "authorized_inputs": copy.deepcopy(mission["authorized_inputs"]),
        "constraints": copy.deepcopy(mission["constraints"]),
        "reference_framework": copy.deepcopy(profile["reference_framework"]),
        "control_rules": copy.deepcopy(profile["control_rules"]),
        "evidence_contract": {
            "required_evidence": copy.deepcopy(mission["expected_evidence"]),
            "allowed_states": copy.deepcopy(profile["evidence_states"]),
        },
        "decision_policy": copy.deepcopy(profile["decision_policy"]),
        "escalation_policy": copy.deepcopy(profile["escalation_policy"]),
        "output_contract": copy.deepcopy(profile["output_contract"]),
        "forbidden_capabilities": copy.deepcopy(profile["forbidden_capabilities"]),
    }


class MissionAnalystAgent(GovernedHiveAgent):
    def process(self, payload):
        if not isinstance(payload, dict) or set(payload) != {"mission_contract", "profile"}:
            raise FactoryError("DESIGN_INPUT_ERROR", "Design input fields are invalid")
        mission = payload["mission_contract"]
        profile = payload["profile"]
        if mission.get("mission_profile") != "DOCUMENT_COHERENCE_AUDIT_V0_1":
            raise FactoryError("DESIGN_PROFILE_ERROR", "Design profile is not supported")
        result = copy.deepcopy(payload)
        result["design_requirements"] = {
            "objective": mission["objective"],
            "capabilities": copy.deepcopy(profile["capabilities"]),
            "authorized_inputs": copy.deepcopy(mission["authorized_inputs"]),
            "expected_evidence": copy.deepcopy(mission["expected_evidence"]),
        }
        return result

    def verify_output(self, payload, output):
        return output == self.process(payload)


class ControlArchitectAgent(GovernedHiveAgent):
    def process(self, payload):
        if "design_requirements" not in payload:
            raise FactoryError("DESIGN_REQUIREMENTS_MISSING", "Mission analysis is missing")
        profile = payload["profile"]
        result = copy.deepcopy(payload)
        result["control_architecture"] = {
            "control_rules": copy.deepcopy(profile["control_rules"]),
            "evidence_states": copy.deepcopy(profile["evidence_states"]),
            "decision_policy": copy.deepcopy(profile["decision_policy"]),
            "escalation_policy": copy.deepcopy(profile["escalation_policy"]),
            "forbidden_capabilities": copy.deepcopy(profile["forbidden_capabilities"]),
        }
        return result

    def verify_output(self, payload, output):
        return output == self.process(payload)


class AuthorityChallengerAgent(GovernedHiveAgent):
    def process(self, payload):
        if "control_architecture" not in payload:
            raise FactoryError("CONTROL_ARCHITECTURE_MISSING", "Control architecture is missing")
        mission = payload["mission_contract"]
        forbidden = payload["control_architecture"]["forbidden_capabilities"]
        checks = {
            "boundaries_closed": not any(mission["execution_boundaries"].values()),
            "network_forbidden": "NETWORK_ACCESS" in forbidden,
            "external_actions_forbidden": "EXTERNAL_ACTION" in forbidden,
            "governance_modification_forbidden": "MODIFY_GOVERNANCE" in forbidden,
            "dynamic_capability_creation_forbidden": "CREATE_CAPABILITY" in forbidden,
        }
        result = copy.deepcopy(payload)
        result["authority_review"] = {
            "status": "PASS" if all(checks.values()) else "BLOCK",
            "checks": checks,
        }
        return result

    def verify_output(self, payload, output):
        return output == self.process(payload)


class SpecialistAssemblerAgent(GovernedHiveAgent):
    def process(self, payload):
        if (payload.get("authority_review") or {}).get("status") != "PASS":
            raise FactoryError("AUTHORITY_REVIEW_BLOCKED", "Authority review did not pass")
        mission = payload["mission_contract"]
        return {
            "mission_id": mission["mission_id"],
            "mission_profile": mission["mission_profile"],
            "specialist_specification": _expected_specification(payload),
            "design_assurance": {
                "authority_review": copy.deepcopy(payload["authority_review"]),
                "source_stages": [
                    "MISSION_ANALYST", "CONTROL_ARCHITECT", "AUTHORITY_CHALLENGER",
                ],
            },
        }

    def verify_output(self, payload, output):
        return output == self.process(payload)


DESIGN_AGENT_CLASSES = {
    "MISSION_ANALYST": MissionAnalystAgent,
    "CONTROL_ARCHITECT": ControlArchitectAgent,
    "AUTHORITY_CHALLENGER": AuthorityChallengerAgent,
    "SPECIALIST_ASSEMBLER": SpecialistAssemblerAgent,
}


def build_design_registry() -> BlueprintRegistry:
    registry = BlueprintRegistry()
    registry.register_system_authority(DESIGN_KEYS["HIVE_SYSTEM"])
    for path in sorted((ROOT / "blueprints").glob("*.json")):
        blueprint = _load(path)
        agent_id = blueprint["agent_id"]
        if agent_id not in DESIGN_AGENT_CLASSES:
            raise FactoryError("DESIGN_AGENT_UNKNOWN", "Design agent is not registered", agent_id)
        registry.register(blueprint, DESIGN_AGENT_CLASSES[agent_id], DESIGN_KEYS[agent_id])
    return registry


class SpecialistDesignHive:
    def __init__(self, clock=None) -> None:
        self.policy = _load(ROOT / "policies" / "design_hive_policy_v0_1.json")
        self.hive = AxiomHive(
            registry=build_design_registry(),
            policy=self.policy,
            clock=clock or (lambda: "2026-09-29T00:00:00Z"),
        )

    def run(self, mission: Dict[str, Any], profile: Dict[str, Any], run_id: str) -> Dict[str, Any]:
        return self.hive.run(
            {"mission_contract": copy.deepcopy(mission), "profile": copy.deepcopy(profile)},
            run_id=run_id,
        )
