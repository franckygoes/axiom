from __future__ import annotations

import copy
from typing import Any, Dict

from . import bootstrap  # noqa: F401
from .common import digest
from .errors import HiveError

from axiom_agent_core import ActionDefinition, ActionRegistry, AgentCore, VerificationResult
from axiom_prompt_kernel import compile_prompt_contract


class GovernedHiveAgent:
    def __init__(self, blueprint: Dict[str, Any]) -> None:
        self.blueprint = copy.deepcopy(blueprint)
        self.agent_id = blueprint["agent_id"]

    def process(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        raise NotImplementedError

    def verify_output(self, payload: Dict[str, Any], output: Dict[str, Any]) -> bool:
        return isinstance(output, dict) and bool(output)

    def _prompt_contract(self, request_id: str) -> Dict[str, Any]:
        action = self.blueprint["action_name"]
        return {
            "schema_version": "0.1",
            "request_id": request_id,
            "prompt_contract": {
                "context": "Local synthetic AXIOM Ruche execution with direct authenticated messages.",
                "role": self.blueprint["agent_name"],
                "task": self.blueprint["mission"],
                "task_type": "HIVE_AGENT_STEP",
                "subobjectives": ["Respect the incoming message", "Return a traceable structured result"],
                "output_contract": {"type": "json_object", "message_types": self.blueprint["emits"]},
                "constraints": [
                    {"id": "HC-001", "kind": "hard", "text": "Do not invent missing evidence."},
                    {"id": "HC-002", "kind": "hard", "text": "Preserve source identifiers."},
                ],
                "success_criteria": ["Output is verified", "Provenance remains explicit"],
                "uncertainties": [],
                "declared_conflicts": [],
                "allowed_actions": [action],
                "forbidden_actions": ["PUBLISH_EXTERNAL"],
                "stop_conditions": ["Step completed", "Contract violation", "External interruption"],
                "verification_requirements": ["Validate output contract", "Validate provenance preservation"],
                "escalation_rules": ["Escalate on invalid evidence", "Escalate on routing violation"],
                "expected_evidence": ["Incoming authenticated message"],
                "trace_level": "DETAILED",
            },
            "risk_inputs": {
                "consequence": {"rating": 1, "rationale": "Synthetic local analysis only."},
                "ambiguity": {"rating": 1, "rationale": "Structured message contract."},
                "constraint_density": {"rating": 2, "rationale": "Blueprint and Hive constraints apply."},
                "domain_sensitivity": {"rating": 1, "rationale": "Fictional crisis exercise."},
                "irreversibility": {"rating": 0, "rationale": "In-memory output can be discarded."},
                "verification_difficulty": {"rating": 1, "rationale": "Deterministic synthetic verifier."},
            },
            "execution_context": {
                "preferred_mode": "STRICT",
                "adaptive_justification": "",
                "requested_adaptation_level": "A0",
                "adaptation_required": False,
                "external_release": False,
                "automated_downstream": False,
                "formal_output": True,
                "human_gate_available": False,
            },
        }

    def execute(self, incoming_message: Dict[str, Any], control, clock) -> Dict[str, Any]:
        request_id = "%s-%s" % (incoming_message["run_id"], self.agent_id)
        packet = compile_prompt_contract(self._prompt_contract(request_id))
        action_name = self.blueprint["action_name"]
        registry = ActionRegistry()

        def handler(arguments, context, execution_control):
            execution_control.checkpoint()
            if set(arguments) != {"payload"} or not isinstance(arguments["payload"], dict):
                raise HiveError("AGENT_INPUT_ERROR", "Agent action requires one payload object", self.agent_id)
            return self.process(arguments["payload"])

        def verifier(step, output, context, execution_control):
            execution_control.checkpoint()
            valid = self.verify_output(step["arguments"]["payload"], output)
            return VerificationResult(
                "PASS" if valid else "FAIL",
                {"agent_id": self.agent_id, "input_message_id": incoming_message["message_id"]},
                1000 if valid else 0,
                "Agent-specific deterministic verification passed." if valid else "Agent output rejected.",
            )

        registry.register(ActionDefinition(action_name, handler, verifier, "NONE"))
        core_blueprint = {
            "schema_version": "0.1",
            "blueprint_id": self.blueprint["blueprint_id"],
            "agent_id": self.agent_id,
            "agent_name": self.blueprint["agent_name"],
            "agent_version": self.blueprint["blueprint_version"],
            "mission_statement": self.blueprint["mission"],
            "operational_scope": ["AXIOM Ruche synthetic run", "No network", "No publication"],
            "actions_whitelist": [action_name],
            "actions_blacklist": ["PUBLISH_EXTERNAL"],
            "execution_policy": {
                "max_cycles": self.blueprint["max_cycles"],
                "max_retries_per_step": 0,
                "verification_confidence_minimum": self.blueprint["verification_confidence_minimum"],
            },
            "audit_policy": {"trace_level": "DETAILED", "hash_chain_required": True},
        }
        plan = {
            "schema_version": "0.1",
            "execution_id": "EXEC-%s-%s" % (incoming_message["run_id"], self.agent_id),
            "request_id": request_id,
            "compilation_id": packet["compilation_id"],
            "prompt_packet_digest": digest(packet),
            "steps": [{
                "step_id": "STEP-001",
                "action": action_name,
                "arguments": {"payload": copy.deepcopy(incoming_message["payload"])},
                "success_criteria": ["Agent output contract passes deterministic verification"],
            }],
        }
        return AgentCore(registry).execute(packet, core_blueprint, plan, control=control, clock=clock)


class SentinelAgent(GovernedHiveAgent):
    def process(self, payload):
        required = {"case_id", "signals", "hypotheses"}
        if set(payload) != required or not isinstance(payload["signals"], list):
            raise HiveError("CASE_CONTRACT_ERROR", "Case file fields are invalid", self.agent_id)
        facts, reservations, unknowns = [], [], []
        identifiers = set()
        for signal in payload["signals"]:
            fields = {"signal_id", "statement", "source_id", "evidence_status", "claim_key", "claim_value"}
            if not isinstance(signal, dict) or set(signal) != fields or signal["signal_id"] in identifiers:
                raise HiveError("SIGNAL_CONTRACT_ERROR", "Signal is invalid or duplicated", self.agent_id)
            identifiers.add(signal["signal_id"])
            item = copy.deepcopy(signal)
            if signal["evidence_status"] == "CORROBORATED":
                facts.append(item)
            elif signal["evidence_status"] == "UNVERIFIED":
                unknowns.append(item)
            elif signal["evidence_status"] == "SINGLE_SOURCE":
                reservations.append(item)
            else:
                raise HiveError("EVIDENCE_STATUS_ERROR", "Unknown evidence status", signal["signal_id"])
        return {
            "case_id": payload["case_id"], "signals": copy.deepcopy(payload["signals"]),
            "facts": facts, "reservations": reservations, "unknowns": unknowns,
            "hypotheses": copy.deepcopy(payload["hypotheses"]),
        }

    def verify_output(self, payload, output):
        all_ids = {item["signal_id"] for item in payload["signals"]}
        output_ids = {
            item["signal_id"] for group in (output.get("facts", []), output.get("reservations", []), output.get("unknowns", []))
            for item in group
        }
        return all_ids == output_ids and all(item["evidence_status"] == "CORROBORATED" for item in output.get("facts", []))


class AnalystAgent(GovernedHiveAgent):
    def process(self, payload):
        fact_ids = {item["signal_id"] for item in payload["facts"]}
        all_ids = {item["signal_id"] for item in payload["signals"]}
        evaluated = []
        for hypothesis in payload["hypotheses"]:
            if set(hypothesis) != {"hypothesis_id", "statement", "supporting_signal_ids"}:
                raise HiveError("HYPOTHESIS_CONTRACT_ERROR", "Hypothesis fields are invalid", self.agent_id)
            supports = hypothesis["supporting_signal_ids"]
            if any(item not in all_ids for item in supports):
                raise HiveError("HYPOTHESIS_REFERENCE_ERROR", "Hypothesis cites an unknown signal", hypothesis["hypothesis_id"])
            corroborated = len(set(supports) & fact_ids)
            status = "SUPPORTED" if corroborated >= 2 else ("PLAUSIBLE" if corroborated == 1 else "UNSUPPORTED")
            evaluated.append(dict(copy.deepcopy(hypothesis), assessment=status, corroborated_support_count=corroborated))
        result = copy.deepcopy(payload)
        result["evaluated_hypotheses"] = evaluated
        return result

    def verify_output(self, payload, output):
        return output.get("case_id") == payload.get("case_id") and len(output.get("evaluated_hypotheses", [])) == len(payload.get("hypotheses", []))


class ContradictorAgent(GovernedHiveAgent):
    def process(self, payload):
        groups = {}
        for signal in payload["signals"]:
            groups.setdefault(signal["claim_key"], []).append(signal)
        contradictions = []
        for key, signals in sorted(groups.items()):
            values = {str(item["claim_value"]) for item in signals}
            if len(values) > 1:
                contradictions.append({
                    "claim_key": key,
                    "signal_ids": [item["signal_id"] for item in signals],
                    "conflicting_values": sorted(values),
                })
        result = copy.deepcopy(payload)
        result["contradictions"] = contradictions
        return result

    def verify_output(self, payload, output):
        expected = self.process(payload)["contradictions"]
        return output.get("contradictions") == expected


class BriefingAgent(GovernedHiveAgent):
    def process(self, payload):
        facts = payload.get("facts", [])
        contradictions = payload.get("contradictions", [])
        unknowns = payload.get("unknowns", [])
        unsupported = [item for item in payload.get("evaluated_hypotheses", []) if item["assessment"] == "UNSUPPORTED"]
        decision = "BLOCK" if not facts else ("REVIEW" if contradictions or unknowns or unsupported else "PASS")
        fact_lines = ["- [%s] %s" % (item["source_id"], item["statement"]) for item in facts]
        report = "\n".join([
            "# Crisis Briefing", "", "## Verified facts", *(fact_lines or ["- None"]), "",
            "## Contradictions", *( ["- %s" % item["claim_key"] for item in contradictions] or ["- None"] ), "",
            "## Decision", "", decision,
        ])
        return {
            "case_id": payload["case_id"], "decision": decision, "report": report,
            "fact_count": len(facts), "contradiction_count": len(contradictions),
            "unknown_count": len(unknowns), "unsupported_hypothesis_count": len(unsupported),
        }

    def verify_output(self, payload, output):
        expected = self.process(payload)
        return output == expected and all("[%s]" % item["source_id"] in output["report"] for item in payload.get("facts", []))


AGENT_CLASSES = {
    "SENTINEL": SentinelAgent,
    "ANALYST": AnalystAgent,
    "CONTRADICTOR": ContradictorAgent,
    "BRIEFING": BriefingAgent,
}


def factory_for(class_name: str):
    try:
        return AGENT_CLASSES[class_name]
    except KeyError:
        raise HiveError("AGENT_CLASS_UNKNOWN", "Agent class is not implemented", class_name)
