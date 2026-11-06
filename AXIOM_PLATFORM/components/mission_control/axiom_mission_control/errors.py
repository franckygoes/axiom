from __future__ import annotations

from typing import Any, Dict


class MissionControlError(Exception):
    def __init__(self, code: str, message: str, http_status: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.http_status = http_status

    def to_dict(self) -> Dict[str, Any]:
        return {"code": self.code, "message": self.message}
