from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Dict

from . import bootstrap  # noqa: F401
from .common import digest
from .contracts import normalize_case, normalize_mission
from .errors import PromptyError

from axiom_agent_core import ActionDefinition, ActionRegistry, AgentCore, VerificationResult
from axiom_elite import EliteError, assess_mission
from axiom_hive import build_registry as build_hive_registry
from axiom_missions import MissionRegistryError, get_profile as get_registered_profile
from axiom_prompt_kernel import ContractError, compile_prompt_contract


ROOT = Path(__file__).resolve().parents[1]


def load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _policy_profile(policy: Dict[str, Any], profile_id: str) -> Dict[str, Any]:
    profiles = policy.get("profiles")
    if not isinstance(profiles, dict):
        raise PromptyError("PLANNER_POLICY_ERROR", "Planner profiles are invalid")
    if policy.get("dynamic_topology_allowed") is not False or policy.get("unregistered_agents_allowed") is not False:
        raise PromptyError("PLANNER_POLICY_ERROR", "Planner policy permits uncontrolled topology")
    if policy.get("external_actions_allowed") is not False:
        raise PromptyError("PLANNER_POLICY_ERROR", "Planner policy permits external actions")
    try:
        registered = get_registered_profile(profile_id)
    except MissionRegistryError as error:
        raise PromptyError(
            "MISSION_PROFILE_UNKNOWN", "Mission profile is not approved", "mission_profile"
        ) from error
    if profile_id in profiles:
        return copy.deepcopy(profiles[profile_id])
    legacy = profiles.get("FICTIONAL_CRISIS_BRIEFING_V0_1")
    if not isinstance(legacy, dict):
        raise PromptyError("PLANNER_POLICY_ERROR", "Evidence-analysis topology is missing")
    profile = copy.deepcopy(legacy)
    profile["role"] = "Governed architect of a bounded AXIOM %s evidence-analysis hive" % (
        registered["domain"].lower()
    )
    profile["registered_profile"] = registered
    return profile


def _prompt_input(mission: Dict[str, Any], profile: Dict[str, Any], policy: Dict[str, Any]) -> Dict[str, Any]:
    constraints = copy.deepcopy(mission["constraints"])
    identifiers = {item["id"] for item in constraints}
    for identifier, text in (
        ("AXIOM-PLAN-001", "Use only agents registered by the approved Ruche profile."),
        ("AXIOM-PLAN-002", "Do not perform network, publication or external actions."),
        ("AXIOM-PLAN-003", "Bind the plan to the exact supplied case and Blueprint digests."),
    ):
        if identifier not in identifiers:
            constraints.append({"id": identifier, "kind": "hard", "text": text})
    registered = profile.get("registered_profile")
    if registered is not None and "AXIOM-MISSION-BOUNDARY" not in identifiers:
        constraints.append({
            "id": "AXIOM-MISSION-BOUNDARY",
            "kind": "hard",
            "text": registered["safety_boundary"],
        })
    forbidden_actions = list(policy["forbidden_actions"])
    for action in (registered or {}).get("forbidden_actions", []):
        if action not in forbidden_actions:
            forbidden_actions.append(action)
    return {
        "schema_version": "0.1",
        "request_id": mission["mission_id"],
        "prompt_contract": {
            "context": " ".join(mission["context"]),
            "role": profile["role"],
            "task": mission["objective"],
            "task_type": profile["task_type"],
            "subobjectives": list(mission["success_criteria"]),
            "output_contract": copy.deepcopy(profile["output_contract"]),
            "constraints": constraints,
            "success_criteria": list(mission["success_criteria"]),
            "uncertainties": [
                {"id": item["id"], "text": item["question"], "blocking": item["blocking"]}
                for item in mission["uncertainties"]
            ],
            "declared_conflicts": [],
            "allowed_actions": ["BUILD_HIVE_PLAN"],
            "forbidden_actions": forbidden_actions,
            "stop_conditions": list(profile["stop_conditions"]),
            "verification_requirements": list(profile["verification_requirements"]),
            "escalation_rules": list(profile["escalation_rules"]),
            "expected_evidence": list(mission["expected_evidence"]),
            "trace_level": "DETAILED",
        },
        "risk_inputs": copy.deepcopy(mission["risk_inputs"]),
        "execution_context": copy.deepcopy(mission["execution_context"]),
    }


def _compose_hive_plan(arguments: Dict[str, Any], hive_registry=None) -> Dict[str, Any]:
    required = {"mission", "case_file", "elite_assessment", "prompt_binding", "profile"}
    if not isinstance(arguments, dict) or set(arguments) != required:
        raise PromptyError("ACTION_INPUT_ERROR", "BUILD_HIVE_PLAN arguments are invalid")
    mission = arguments["mission"]
    case_file = arguments["case_file"]
    elite_assessment = arguments["elite_assessment"]
    prompt_binding = arguments["prompt_binding"]
    profile = arguments["profile"]
    registry = hive_registry or build_hive_registry()
    sequence = profile["agent_sequence"]
    agents = []
    for agent_id in sequence:
        blueprint = registry.blueprint(agent_id)
        agents.append({
            "agent_id": agent_id,
            "blueprint_id": blueprint["blueprint_id"],
            "blueprint_digest": registry.blueprint_digest(agent_id),
            "accepts": list(blueprint["accepts"]),
            "emits": list(blueprint["emits"]),
        })
    payload = {
        "schema_version": "0.1",
        "mission_id": mission["mission_id"],
        "mission_profile": mission["mission_profile"],
        "input_binding": {
            "contract": profile["input_contract"],
            "case_id": case_file["case_id"],
            "case_digest": digest(case_file),
        },
        "elite_binding": {
            "assessment_id": elite_assessment["assessment_id"],
            "assessment_digest": digest(elite_assessment),
            "status": elite_assessment["status"],
        },
        "prompt_binding": copy.deepcopy(prompt_binding),
        "topology": {
            "agent_sequence": list(sequence),
            "routes": copy.deepcopy(profile["routes"]),
            "maximum_messages": profile["maximum_messages"],
            "direct_agent_messages_required": True,
            "external_routes_allowed": False,
        },
        "agents": agents,
        "stop_conditions": list(profile["stop_conditions"]),
        "authorization": {
            "status": "READY",
            "generated_by": "PROMPTY_PLANNER",
            "planner_version": "0.2.0",
            "requires_governance_after_execution": True,
        },
    }
    return {"plan_id": digest(payload), **payload}


def _build_action(arguments, context, control):
    control.checkpoint()
    return _compose_hive_plan(copy.deepcopy(arguments))


def _verify_action(step, output, context, control):
    control.checkpoint()
    try:
        expected = _compose_hive_plan(step["arguments"])
        valid = output == expected and output.get("authorization", {}).get("status") == "READY"
    except Exception:
        valid = False
        expected = None
    return VerificationResult(
        status="PASS" if valid else "FAIL",
        evidence={
            "plan_id_matches": bool(valid and output.get("plan_id") == expected.get("plan_id")),
            "case_bound": bool(valid and output.get("input_binding", {}).get("case_digest")),
            "agent_count": len(output.get("agents", [])) if isinstance(output, dict) else 0,
        },
        confidence_milli=1000 if valid else 0,
        summary="Hive Plan is exact, bounded and verified." if valid else "Hive Plan verification failed.",
    )


def build_action_registry(hive_registry=None) -> ActionRegistry:
    registry = ActionRegistry()

    def build_action(arguments, context, control):
        control.checkpoint()
        return _compose_hive_plan(copy.deepcopy(arguments), hive_registry)

    def verify_action(step, output, context, control):
        control.checkpoint()
        try:
            expected = _compose_hive_plan(step["arguments"], hive_registry)
            valid = output == expected and output.get("authorization", {}).get("status") == "READY"
        except Exception:
            valid = False
            expected = None
        return VerificationResult(
            status="PASS" if valid else "FAIL",
            evidence={
                "plan_id_matches": bool(valid and output.get("plan_id") == expected.get("plan_id")),
                "case_bound": bool(valid and output.get("input_binding", {}).get("case_digest")),
                "agent_count": len(output.get("agents", [])) if isinstance(output, dict) else 0,
            },
            confidence_milli=1000 if valid else 0,
            summary="Hive Plan is exact, bounded and verified." if valid else "Hive Plan verification failed.",
        )

    registry.register(ActionDefinition("BUILD_HIVE_PLAN", build_action, verify_action, "NONE"))
    return registry


class PromptyPlanner:
    def __init__(self, policy=None, blueprint=None, clock=None, hive_registry=None):
        self.policy = copy.deepcopy(policy or load_json(ROOT / "policies" / "planner_policy_v0_1.json"))
        self.blueprint = copy.deepcopy(blueprint or load_json(ROOT / "blueprints" / "prompty_planner.json"))
        self.clock = clock or (lambda: "2026-08-21T00:00:00Z")
        self.hive_registry = hive_registry

    def plan(self, mission_document: Any, case_document: Any) -> Dict[str, Any]:
        try:
            mission = normalize_mission(mission_document)
            profile = _policy_profile(self.policy, mission["mission_profile"])
            case_file = normalize_case(case_document, mission["case_id"])
            elite_assessment = assess_mission(mission, case_file)
            if elite_assessment["status"] != "PASS":
                return {
                    "schema_version": "0.1",
                    "planner_version": "0.2.0",
                    "mission_id": mission["mission_id"],
                    "status": {
                        "NEEDS_INPUT": "NEEDS_INPUT",
                        "REVIEW": "REVIEW",
                        "BLOCK": "BLOCKED",
                    }[elite_assessment["status"]],
                    "questions": list(elite_assessment["questions"]),
                    "elite_assessment": elite_assessment,
                    "prompt_packet": None,
                    "agent_core": None,
                    "hive_plan": None,
                    "error": None,
                }
            prompt_packet = compile_prompt_contract(_prompt_input(mission, profile, self.policy))
            if prompt_packet["status"] not in {"PASS", "PASS_WITH_LIMITS"} or not prompt_packet["release"]["automation_eligible"]:
                return {
                    "schema_version": "0.1",
                    "planner_version": "0.2.0",
                    "mission_id": mission["mission_id"],
                    "status": "REVIEW" if prompt_packet["status"] == "ESCALATE" else "BLOCKED",
                    "questions": [],
                    "elite_assessment": elite_assessment,
                    "prompt_packet": prompt_packet,
                    "agent_core": None,
                    "hive_plan": None,
                    "error": None,
                }
            prompt_binding = {
                "request_id": prompt_packet["request_id"],
                "compilation_id": prompt_packet["compilation_id"],
                "prompt_packet_digest": digest(prompt_packet),
            }
            arguments = {
                "mission": mission,
                "case_file": case_file,
                "elite_assessment": elite_assessment,
                "prompt_binding": prompt_binding,
                "profile": profile,
            }
            execution_plan = {
                "schema_version": "0.1",
                "execution_id": "EXEC-PROMPTY-" + digest(arguments).split(":", 1)[1][:16].upper(),
                "request_id": prompt_packet["request_id"],
                "compilation_id": prompt_packet["compilation_id"],
                "prompt_packet_digest": digest(prompt_packet),
                "steps": [{
                    "step_id": "STEP-001",
                    "action": "BUILD_HIVE_PLAN",
                    "arguments": arguments,
                    "success_criteria": list(profile["verification_requirements"]),
                }],
            }
            agent_result = AgentCore(build_action_registry(self.hive_registry)).execute(
                prompt_packet,
                self.blueprint,
                execution_plan,
                clock=self.clock,
            )
            ready = agent_result["status"] == "COMPLETED" and len(agent_result["verified_steps"]) == 1
            return {
                "schema_version": "0.1",
                "planner_version": "0.2.0",
                "mission_id": mission["mission_id"],
                "status": "READY" if ready else "SAFE_STOP",
                "questions": [],
                "elite_assessment": elite_assessment,
                "prompt_packet": prompt_packet,
                "agent_core": agent_result,
                "hive_plan": copy.deepcopy(agent_result["verified_steps"][0]["output"]) if ready else None,
                "error": None,
            }
        except PromptyError as error:
            return {
                "schema_version": "0.1",
                "planner_version": "0.2.0",
                "mission_id": mission_document.get("mission_id") if isinstance(mission_document, dict) else None,
                "status": "CONTRACT_ERROR",
                "questions": [],
                "elite_assessment": None,
                "prompt_packet": None,
                "agent_core": None,
                "hive_plan": None,
                "error": error.to_dict(),
            }
        except (ContractError, EliteError) as error:
            return {
                "schema_version": "0.1",
                "planner_version": "0.2.0",
                "mission_id": mission_document.get("mission_id") if isinstance(mission_document, dict) else None,
                "status": "CONTRACT_ERROR",
                "questions": [],
                "elite_assessment": None,
                "prompt_packet": None,
                "agent_core": None,
                "hive_plan": None,
                "error": error.to_dict(),
            }
