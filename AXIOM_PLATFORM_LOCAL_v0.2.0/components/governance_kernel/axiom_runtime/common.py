"""Shared deterministic helpers for AXIOM Validation Runtime v1.0."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any


RUNTIME_VERSION = "v1.0"


def canonical_json(value: Any) -> str:
    """Serialize a value deterministically for hashing and persistence."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def stable_run_id(*values: Any) -> str:
    """Derive a stable run identifier from the governed inputs."""
    digest = hashlib.sha256(canonical_json(values).encode("utf-8")).hexdigest()
    return f"axiom-{digest[:20]}"


def utc_now() -> str:
    """Return an RFC 3339 UTC timestamp."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
