from __future__ import annotations

import sys
from pathlib import Path


COMPONENTS_ROOT = Path(__file__).resolve().parents[2]
for component in ("ruche", "prompty_planner", "prompt_kernel", "agent_core", "elite_agent", "mission_registry"):
    path = str(COMPONENTS_ROOT / component)
    if path not in sys.path:
        sys.path.insert(0, path)
