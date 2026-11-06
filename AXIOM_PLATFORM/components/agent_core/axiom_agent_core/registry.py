"""Explicit registry for governed actions and their mandatory verifiers."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any, Callable, Dict

from .control import ExecutionControl
from .errors import CoreError


ActionHandler = Callable[[Dict[str, Any], Dict[str, Any], ExecutionControl], Any]
ActionVerifier = Callable[
    [Dict[str, Any], Any, Dict[str, Any], ExecutionControl], "VerificationResult"
]


@dataclass(frozen=True)
class VerificationResult:
    status: str
    evidence: Any
    confidence_milli: int
    summary: str

    def __post_init__(self) -> None:
        if self.status not in {"PASS", "RETRY", "FAIL", "ESCALATE"}:
            raise ValueError("Invalid verification status")
        if (
            isinstance(self.confidence_milli, bool)
            or not isinstance(self.confidence_milli, int)
            or not 0 <= self.confidence_milli <= 1000
        ):
            raise ValueError("confidence_milli must be an integer from 0 to 1000")
        if not isinstance(self.summary, str) or not self.summary.strip():
            raise ValueError("Verification summary is required")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "evidence": self.evidence,
            "confidence_milli": self.confidence_milli,
            "summary": self.summary,
        }


@dataclass(frozen=True)
class ActionDefinition:
    name: str
    handler: ActionHandler
    verifier: ActionVerifier
    side_effect: str = "NONE"

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or re.fullmatch(r"[A-Z][A-Z0-9_]*", self.name) is None:
            raise ValueError("Action names must be uppercase identifiers")
        if self.side_effect not in {"NONE", "LOCAL_REVERSIBLE", "EXTERNAL"}:
            raise ValueError("Unknown side-effect class")
        if not callable(self.handler) or not callable(self.verifier):
            raise ValueError("Every action requires a handler and a verifier")


class ActionRegistry:
    def __init__(self) -> None:
        self._actions: Dict[str, ActionDefinition] = {}

    def register(self, action: ActionDefinition) -> None:
        if action.name in self._actions:
            raise CoreError("DUPLICATE_ACTION", "Action is already registered", action.name)
        self._actions[action.name] = action

    def resolve(self, name: str) -> ActionDefinition:
        try:
            return self._actions[name]
        except KeyError:
            raise CoreError("ACTION_NOT_REGISTERED", "Action is not registered", name)

    def names(self) -> tuple:
        return tuple(sorted(self._actions))
