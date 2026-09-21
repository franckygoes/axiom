from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any, Dict


ROOT = Path(__file__).resolve().parents[1]


def _load(name: str) -> Dict[str, Any]:
    return json.loads((ROOT / "examples" / name).read_text(encoding="utf-8"))


def prompt_packet() -> Dict[str, Any]:
    return _load("prompt_kernel_packet.json")


def blueprint() -> Dict[str, Any]:
    return _load("local_note_blueprint.json")


def plan() -> Dict[str, Any]:
    return _load("local_note_plan.json")


def canonical_digest(value: Any) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def bind(packet: Dict[str, Any], execution: Dict[str, Any]) -> None:
    execution["request_id"] = packet["request_id"]
    execution["compilation_id"] = packet["compilation_id"]
    execution["prompt_packet_digest"] = canonical_digest(packet)


def clone_all():
    return copy.deepcopy(prompt_packet()), copy.deepcopy(blueprint()), copy.deepcopy(plan())


def single_action_contract(action_name: str):
    packet, agent, execution = clone_all()
    packet["agent_interface"]["agent_task_packet"]["allowed_actions"] = [action_name]
    packet["agent_interface"]["agent_task_packet"]["forbidden_actions"] = []
    agent["actions_whitelist"] = [action_name]
    agent["actions_blacklist"] = []
    execution["steps"] = [
        {
            "step_id": "STEP-ONLY",
            "action": action_name,
            "arguments": {},
            "success_criteria": ["Controlled test outcome"],
        }
    ]
    bind(packet, execution)
    return packet, agent, execution
