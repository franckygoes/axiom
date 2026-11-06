from __future__ import annotations

import copy
import re
from typing import Any, Dict

from .common import digest
from .errors import HiveError


def _object(value: Any, path: str) -> Dict[str, Any]:
    if not isinstance(value, dict):
        raise HiveError("HIVE_PLAN_CONTRACT_ERROR", "Expected an object", path)
    return value


def validate_hive_plan(
    document: Any,
    case_file: Dict[str, Any],
    policy: Dict[str, Any],
    registry,
) -> Dict[str, Any]:
    plan = _object(document, "hive_plan")
    fields = {
        "schema_version", "plan_id", "mission_id", "mission_profile", "input_binding",
        "elite_binding", "prompt_binding", "topology", "agents", "stop_conditions", "authorization",
    }
    if set(plan) != fields or plan.get("schema_version") != "0.1":
        raise HiveError("HIVE_PLAN_CONTRACT_ERROR", "Hive Plan fields or schema are invalid")
    expected_id = digest({key: value for key, value in plan.items() if key != "plan_id"})
    if plan.get("plan_id") != expected_id:
        raise HiveError("HIVE_PLAN_INTEGRITY_ERROR", "Hive Plan digest is invalid", "plan_id")
    if plan.get("mission_profile") not in policy["mission_profiles"]:
        raise HiveError("HIVE_PLAN_PROFILE_ERROR", "Hive Plan profile is not supported", "mission_profile")
    if not isinstance(plan.get("mission_id"), str) or not plan["mission_id"].strip():
        raise HiveError("HIVE_PLAN_CONTRACT_ERROR", "mission_id is required", "mission_id")

    binding = _object(plan.get("input_binding"), "input_binding")
    if set(binding) != {"contract", "case_id", "case_digest"}:
        raise HiveError("HIVE_PLAN_CONTRACT_ERROR", "Input binding is invalid", "input_binding")
    if binding["contract"] != policy["input_contract"]:
        raise HiveError("HIVE_PLAN_INPUT_ERROR", "Input contract is not supported", "input_binding.contract")
    if binding["case_id"] != case_file.get("case_id") or binding["case_digest"] != digest(case_file):
        raise HiveError("HIVE_PLAN_INPUT_ERROR", "Hive Plan is not bound to the exact case", "input_binding")

    elite = _object(plan.get("elite_binding"), "elite_binding")
    if set(elite) != {"assessment_id", "assessment_digest", "status"}:
        raise HiveError("HIVE_PLAN_ELITE_ERROR", "ELITE assessment binding is invalid", "elite_binding")
    if elite["status"] != "PASS":
        raise HiveError("HIVE_PLAN_ELITE_ERROR", "ELITE did not authorize planning", "elite_binding.status")
    for field in ("assessment_id", "assessment_digest"):
        if not isinstance(elite[field], str) or re.fullmatch(r"sha256:[0-9a-f]{64}", elite[field]) is None:
            raise HiveError("HIVE_PLAN_ELITE_ERROR", "ELITE digest is invalid", "elite_binding.%s" % field)

    prompt = _object(plan.get("prompt_binding"), "prompt_binding")
    if set(prompt) != {"request_id", "compilation_id", "prompt_packet_digest"}:
        raise HiveError("HIVE_PLAN_CONTRACT_ERROR", "Prompt binding is invalid", "prompt_binding")
    if prompt["request_id"] != plan["mission_id"]:
        raise HiveError("HIVE_PLAN_PROMPT_ERROR", "Prompt request and mission identifiers differ")
    for field in ("compilation_id", "prompt_packet_digest"):
        if not isinstance(prompt[field], str) or re.fullmatch(r"sha256:[0-9a-f]{64}", prompt[field]) is None:
            raise HiveError("HIVE_PLAN_PROMPT_ERROR", "Prompt digest is invalid", "prompt_binding.%s" % field)

    topology = _object(plan.get("topology"), "topology")
    topology_fields = {
        "agent_sequence", "routes", "maximum_messages",
        "direct_agent_messages_required", "external_routes_allowed",
    }
    if set(topology) != topology_fields:
        raise HiveError("HIVE_PLAN_TOPOLOGY_ERROR", "Topology fields are invalid")
    if topology["agent_sequence"] != policy["pipeline"] or topology["routes"] != policy["routes"]:
        raise HiveError("HIVE_PLAN_TOPOLOGY_ERROR", "Topology differs from the governed Ruche policy")
    if topology["maximum_messages"] != policy["maximum_messages"]:
        raise HiveError("HIVE_PLAN_TOPOLOGY_ERROR", "Message budget differs from policy")
    if topology["direct_agent_messages_required"] is not True or topology["external_routes_allowed"] is not False:
        raise HiveError("HIVE_PLAN_TOPOLOGY_ERROR", "Direct local messaging constraints were weakened")

    raw_agents = plan.get("agents")
    if not isinstance(raw_agents, list) or len(raw_agents) != len(policy["pipeline"]):
        raise HiveError("HIVE_PLAN_AGENT_ERROR", "Agent list is incomplete")
    expected_agents = []
    for agent_id in policy["pipeline"]:
        blueprint = registry.blueprint(agent_id)
        expected_agents.append({
            "agent_id": agent_id,
            "blueprint_id": blueprint["blueprint_id"],
            "blueprint_digest": registry.blueprint_digest(agent_id),
            "accepts": list(blueprint["accepts"]),
            "emits": list(blueprint["emits"]),
        })
    if raw_agents != expected_agents:
        raise HiveError("HIVE_PLAN_AGENT_ERROR", "Agent Blueprint bindings are invalid")

    stops = plan.get("stop_conditions")
    if not isinstance(stops, list) or not stops or len(stops) != len(set(stops)):
        raise HiveError("HIVE_PLAN_CONTRACT_ERROR", "Stop conditions are invalid")
    authorization = _object(plan.get("authorization"), "authorization")
    if authorization != {
        "status": "READY",
        "generated_by": "PROMPTY_PLANNER",
        "planner_version": "0.1.0",
        "requires_governance_after_execution": True,
    }:
        raise HiveError("HIVE_PLAN_AUTHORIZATION_ERROR", "Plan authorization is invalid")
    return copy.deepcopy(plan)
