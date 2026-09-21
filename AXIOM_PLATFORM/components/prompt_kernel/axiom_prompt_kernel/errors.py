"""Contract errors emitted by the Prompt Kernel."""

from __future__ import annotations

from typing import Any, Dict, List, Optional


class ContractError(ValueError):
    """Fail-closed error for an invalid Prompt Kernel input contract."""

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
            "status": "CONTRACT_ERROR",
            "error": {
                "code": self.code,
                "message": self.message,
                "path": self.path,
                "details": self.details,
            },
        }
