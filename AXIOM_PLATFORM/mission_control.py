#!/usr/bin/env python3
"""Portable launcher for the local AXIOM Mission Control application."""

from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
COMPONENT = ROOT / "components" / "mission_control"
if str(COMPONENT) not in sys.path:
    sys.path.insert(0, str(COMPONENT))

from axiom_mission_control.server import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
