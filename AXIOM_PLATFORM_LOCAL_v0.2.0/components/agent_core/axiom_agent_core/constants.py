"""Versioned Agent Core policy constants."""

from __future__ import annotations

import json
from pathlib import Path


POLICY_PATH = Path(__file__).resolve().parents[1] / "policies" / "agent_core_policy_v0_1.json"
POLICY = json.loads(POLICY_PATH.read_text(encoding="utf-8"))

CORE_VERSION = POLICY["agent_core_version"]
BLUEPRINT_SCHEMA_VERSION = "0.1"
PLAN_SCHEMA_VERSION = "0.1"
RESULT_SCHEMA_VERSION = "0.1"
ACCEPTED_KERNEL = dict(POLICY["accepted_prompt_kernel"])
STATES = tuple(POLICY["states"])
TRANSITIONS = {state: tuple(targets) for state, targets in POLICY["transitions"].items()}
TERMINAL_STATES = frozenset(POLICY["terminal_states"])
ALLOWED_SIDE_EFFECTS = frozenset(POLICY["execution"]["allowed_side_effects"])
MAXIMUM_CYCLES_LIMIT = int(POLICY["execution"]["maximum_cycles_limit"])
MAXIMUM_RETRIES_LIMIT = int(POLICY["execution"]["maximum_retries_per_step_limit"])


def _validate_policy() -> None:
    required_states = {
        "CREATED",
        "VALIDATING",
        "VALIDATED",
        "PERCEIVING",
        "PERCEIVED",
        "PLANNING",
        "PLANNED",
        "ACTING",
        "VERIFYING",
        "ADJUSTING",
        "COMPLETED",
        "ESCALATED",
        "BLOCKED",
        "INTERRUPTED",
        "FAILED",
    }
    if set(STATES) != required_states or not TERMINAL_STATES.issubset(STATES):
        raise RuntimeError("Invalid Agent Core state policy")
    if set(TRANSITIONS) != set(STATES):
        raise RuntimeError("Agent Core transition policy does not cover every state")
    if any(target not in STATES for targets in TRANSITIONS.values() for target in targets):
        raise RuntimeError("Agent Core transition policy contains an unknown state")
    execution = POLICY["execution"]
    if not all(
        execution[item]
        for item in (
            "single_action_per_cycle",
            "verification_required_each_cycle",
            "interruptibility_required",
        )
    ):
        raise RuntimeError("Mandatory Agent Core controls cannot be disabled")
    if execution["external_actions_allowed"] or "EXTERNAL" in ALLOWED_SIDE_EFFECTS:
        raise RuntimeError("Agent Core v0.1 must reject external actions")
    if MAXIMUM_CYCLES_LIMIT <= 0 or MAXIMUM_RETRIES_LIMIT < 0:
        raise RuntimeError("Invalid Agent Core execution limits")


_validate_policy()
