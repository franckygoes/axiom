"""Hash-chained Agent Core audit journal."""

from __future__ import annotations

import copy
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from .errors import CoreError


GENESIS_HASH = "0" * 64


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _hash(value: Any) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class AuditJournal:
    def __init__(
        self,
        execution_id: str,
        path: Optional[Path] = None,
        clock: Callable[[], str] = _utc_now,
    ) -> None:
        self.execution_id = execution_id
        self.path = path
        self.clock = clock
        self._events: List[Dict[str, Any]] = []
        if self.path is not None:
            try:
                if self.path.exists() and self.path.stat().st_size:
                    raise CoreError(
                        "AUDIT_PATH_NOT_EMPTY", "Audit path must be new or empty", str(self.path)
                    )
            except OSError as error:
                raise CoreError("AUDIT_PATH_ERROR", str(error), str(self.path))

    def append(self, state: str, event_type: str, details: Dict[str, Any]) -> Dict[str, Any]:
        timestamp = self.clock()
        if not isinstance(timestamp, str) or not timestamp.strip():
            raise CoreError("AUDIT_CLOCK_ERROR", "Audit clock must return a non-empty string")
        try:
            payload = {
                "event_index": len(self._events),
                "execution_id": self.execution_id,
                "timestamp": timestamp,
                "state": state,
                "event_type": event_type,
                "details": copy.deepcopy(details),
                "previous_hash": self._events[-1]["event_hash"] if self._events else GENESIS_HASH,
            }
            event = dict(payload)
            event["event_hash"] = _hash(payload)
        except (TypeError, ValueError) as error:
            raise CoreError("AUDIT_SERIALIZATION_ERROR", str(error))
        if self.path is not None:
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                with self.path.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps(event, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n")
                    stream.flush()
            except (OSError, TypeError, ValueError) as error:
                raise CoreError("AUDIT_WRITE_ERROR", str(error), str(self.path))
        self._events.append(event)
        return copy.deepcopy(event)

    def events(self) -> List[Dict[str, Any]]:
        return copy.deepcopy(self._events)

    def final_hash(self) -> str:
        return self._events[-1]["event_hash"] if self._events else GENESIS_HASH

    @staticmethod
    def verify(events: List[Dict[str, Any]]) -> bool:
        try:
            previous = GENESIS_HASH
            for index, event in enumerate(events):
                if event.get("event_index") != index or event.get("previous_hash") != previous:
                    return False
                payload = {key: value for key, value in event.items() if key != "event_hash"}
                if event.get("event_hash") != _hash(payload):
                    return False
                previous = event["event_hash"]
            return True
        except (AttributeError, KeyError, TypeError, ValueError):
            return False
