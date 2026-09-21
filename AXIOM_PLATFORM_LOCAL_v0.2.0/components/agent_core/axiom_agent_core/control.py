"""Cooperative interruption and execution budget control."""

from __future__ import annotations

import threading

from .errors import CoreError


class ExecutionControl:
    """Thread-safe cooperative stop flag shared with governed actions."""

    def __init__(self) -> None:
        self._interrupt = threading.Event()
        self._reason = ""

    def interrupt(self, reason: str = "external_interrupt") -> None:
        self._reason = reason.strip() or "external_interrupt"
        self._interrupt.set()

    @property
    def interrupted(self) -> bool:
        return self._interrupt.is_set()

    @property
    def reason(self) -> str:
        return self._reason or "external_interrupt"

    def checkpoint(self) -> None:
        if self.interrupted:
            raise CoreError("EXECUTION_INTERRUPTED", self.reason)
