from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
for component in ("prompt_kernel", "agent_core"):
    value = str(ROOT / "components" / component)
    if value not in sys.path:
        sys.path.insert(0, value)
