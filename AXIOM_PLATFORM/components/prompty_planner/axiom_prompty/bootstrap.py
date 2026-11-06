from __future__ import annotations

import sys
from pathlib import Path


PLATFORM_ROOT = Path(__file__).resolve().parents[3]
for component in ("elite_agent", "prompt_kernel", "agent_core", "ruche", "mission_registry"):
    value = str(PLATFORM_ROOT / "components" / component)
    if value not in sys.path:
        sys.path.insert(0, value)
