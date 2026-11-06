from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Dict

from . import bootstrap  # noqa: F401
from .agents import factory_for
from .common import digest
from .errors import HiveError
from .messages import DirectMessageLedger
from .plans import validate_hive_plan
from .registry import BlueprintRegistry

from axiom_agent_core import CoreError, ExecutionControl


ROOT = Path(__file__).resolve().parents[1]
DEMO_KEYS = {
    "HIVE_SYSTEM": b"local-demo-system-key-0001",
    "SENTINEL": b"local-demo-sentinel-key-01",
    "ANALYST": b"local-demo-analyst-key-001",
    "CONTRADICTOR": b"local-demo-contradict-key1",
    "BRIEFING": b"local-demo-briefing-key-01",
}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def build_registry(keys=None) -> BlueprintRegistry:
    keys = keys or DEMO_KEYS
    registry = BlueprintRegistry()
    registry.register_system_authority(keys["HIVE_SYSTEM"])
    for path in sorted((ROOT / "blueprints").glob("*.json")):
        blueprint = load_json(path)
        registry.register(blueprint, factory_for(blueprint["agent_class"]), keys[blueprint["agent_id"]])
    return registry


class AxiomHive:
    def __init__(self, registry=None, policy=None, clock=None) -> None:
        self.registry = registry or build_registry()
        self.policy = copy.deepcopy(policy or load_json(ROOT / "policies" / "hive_policy_v0_1.json"))
        if (
            isinstance(self.policy, dict)
            and "mission_profile" in self.policy
            and "default_mission_profile" not in self.policy
            and "mission_profiles" not in self.policy
        ):
            legacy_profile = self.policy.pop("mission_profile")
            self.policy["default_mission_profile"] = legacy_profile
            self.policy["mission_profiles"] = [legacy_profile]
        self.clock = clock or (lambda: "2026-08-21T00:00:00Z")
        self._validate_policy()

    def _validate_policy(self):
        required = {
            "policy_id", "policy_version", "hive_id", "default_mission_profile", "mission_profiles",
            "input_contract", "input_message_type", "pipeline", "routes",
            "maximum_messages", "external_routes_allowed",
            "direct_agent_messages_required", "message_authentication", "message_integrity",
        }
        if not isinstance(self.policy, dict) or set(self.policy) != required:
            raise HiveError("HIVE_POLICY_ERROR", "Hive policy fields are invalid")
        if self.policy.get("external_routes_allowed") is not False:
            raise HiveError("HIVE_POLICY_ERROR", "External routes must be disabled")
        if self.policy.get("direct_agent_messages_required") is not True:
            raise HiveError("HIVE_POLICY_ERROR", "Direct governed messaging is mandatory")
        pipeline = self.policy.get("pipeline")
        if not isinstance(pipeline, list) or not pipeline or len(pipeline) != len(set(pipeline)):
            raise HiveError("HIVE_POLICY_ERROR", "Pipeline must be non-empty and unique")
        if set(pipeline) != set(self.registry.agent_ids()):
            raise HiveError("HIVE_POLICY_ERROR", "Registered agents and pipeline differ")
        expected_routes = {"HIVE_SYSTEM": [pipeline[0]]}
        for index, agent_id in enumerate(pipeline):
            expected_routes[agent_id] = [pipeline[index + 1]] if index + 1 < len(pipeline) else ["HIVE_SYSTEM"]
        if self.policy.get("routes") != expected_routes:
            raise HiveError("HIVE_POLICY_ERROR", "Route topology or message budget is invalid")
        if self.policy.get("maximum_messages") != len(pipeline) + 1:
            raise HiveError("HIVE_POLICY_ERROR", "Message budget must match the fixed pipeline")
        for field in ("hive_id", "default_mission_profile", "input_contract", "input_message_type"):
            if not isinstance(self.policy.get(field), str) or not self.policy[field].strip():
                raise HiveError("HIVE_POLICY_ERROR", "%s is required" % field)
        profiles = self.policy.get("mission_profiles")
        if (
            not isinstance(profiles, list) or not profiles or len(profiles) != len(set(profiles))
            or any(not isinstance(item, str) or not item.strip() for item in profiles)
            or self.policy["default_mission_profile"] not in profiles
        ):
            raise HiveError("HIVE_POLICY_ERROR", "Mission profile allow-list is invalid")
        if self.policy.get("message_authentication") != "HMAC-SHA256" or self.policy.get("message_integrity") != "SHA-256":
            raise HiveError("HIVE_POLICY_ERROR", "Message security policy is invalid")

    def run(self, case_file: Dict[str, Any], run_id: str = "RUN-DEMO-001", control=None, hive_plan=None) -> Dict[str, Any]:
        control = control or ExecutionControl()
        ledger = DirectMessageLedger(
            self.policy["hive_id"], run_id, self.registry, self.policy["routes"], self.clock
        )
        agent_runs = []
        active_plan_id = None
        active_mission_profile = self.policy["default_mission_profile"]
        try:
            if hive_plan is not None:
                candidate_profile = hive_plan.get("mission_profile") if isinstance(hive_plan, dict) else None
                if candidate_profile in self.policy["mission_profiles"]:
                    active_mission_profile = candidate_profile
                validated_plan = validate_hive_plan(hive_plan, case_file, self.policy, self.registry)
                active_plan_id = validated_plan["plan_id"]
                active_mission_profile = validated_plan["mission_profile"]
            current = ledger.issue(
                "HIVE_SYSTEM", self.policy["pipeline"][0], self.policy["input_message_type"],
                copy.deepcopy(case_file),
            )
            for agent_id in self.policy["pipeline"]:
                control.checkpoint()
                if current["recipient"] != agent_id:
                    raise HiveError("PIPELINE_ORDER_ERROR", "Message recipient differs from pipeline", agent_id)
                ledger.verify(current)
                agent = self.registry.instantiate(agent_id)
                core_result = agent.execute(current, control, self.clock)
                agent_runs.append({
                    "agent_id": agent_id,
                    "blueprint_digest": self.registry.blueprint_digest(agent_id),
                    "input_message_id": current["message_id"],
                    "agent_core_result": core_result,
                })
                if core_result["status"] != "COMPLETED" or not core_result["verified_steps"]:
                    return self._result("SAFE_STOP", run_id, ledger, agent_runs, None, core_result["reason"], hive_plan_id=active_plan_id, mission_profile=active_mission_profile)
                output = core_result["verified_steps"][-1]["output"]
                blueprint = self.registry.blueprint(agent_id)
                current = ledger.issue(
                    agent_id, blueprint["allowed_recipient"], blueprint["emits"][0], output
                )
                if len(ledger.messages()) > self.policy["maximum_messages"]:
                    raise HiveError("MESSAGE_BUDGET_EXCEEDED", "Hive message budget exceeded")
            return self._result("COMPLETED", run_id, ledger, agent_runs, current["payload"], "PIPELINE_COMPLETED", hive_plan_id=active_plan_id, mission_profile=active_mission_profile)
        except CoreError as error:
            status = "INTERRUPTED" if error.code == "EXECUTION_INTERRUPTED" else "SAFE_STOP"
            wrapped = HiveError(error.code, error.message, error.path or "")
            return self._result(status, run_id, ledger, agent_runs, None, error.code, wrapped, active_plan_id, active_mission_profile)
        except HiveError as error:
            return self._result("BLOCKED", run_id, ledger, agent_runs, None, error.code, error, active_plan_id, active_mission_profile)
        except Exception as error:
            wrapped = HiveError("HIVE_RUNTIME_ERROR", "%s: %s" % (type(error).__name__, error))
            return self._result("FAILED", run_id, ledger, agent_runs, None, wrapped.code, wrapped, active_plan_id, active_mission_profile)

    def _result(self, status, run_id, ledger, agent_runs, briefing, reason, error=None, hive_plan_id=None, mission_profile=None):
        messages = ledger.messages()
        return {
            "schema_version": "0.1",
            "hive_version": "0.1.0",
            "hive_id": self.policy["hive_id"],
            "mission_profile": mission_profile or self.policy["default_mission_profile"],
            "run_id": run_id,
            "hive_plan_id": hive_plan_id,
            "status": status,
            "reason": reason,
            "registered_agents": list(self.registry.agent_ids()),
            "agent_runs": copy.deepcopy(agent_runs),
            "messages": messages,
            "message_count": len(messages),
            "message_chain_verified": ledger.verify_chain(),
            "final_briefing": copy.deepcopy(briefing),
            "error": error.to_dict() if error else None,
            "result_digest": digest({
                "run_id": run_id, "status": status, "messages": messages,
                "agent_runs": agent_runs, "final_briefing": briefing,
            }),
        }
