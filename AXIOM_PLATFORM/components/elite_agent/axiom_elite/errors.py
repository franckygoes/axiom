from __future__ import annotations


class EliteError(Exception):
    def __init__(self, code: str, message: str, path: str = "") -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.path = path

    def to_dict(self):
        return {"code": self.code, "message": self.message, "path": self.path}
