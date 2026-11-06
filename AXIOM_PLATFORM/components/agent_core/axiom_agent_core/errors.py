"""Fail-closed Agent Core errors."""

from __future__ import annotations

from typing import Any, Dict, List, Optional


class CoreError(RuntimeError):
    def __init__(
        self,
        code: str,
        message: str,
        path: Optional[str] = None,
        details: Optional[List[str]] = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.path = path
        self.details = details or []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "path": self.path,
            "details": list(self.details),
        }
