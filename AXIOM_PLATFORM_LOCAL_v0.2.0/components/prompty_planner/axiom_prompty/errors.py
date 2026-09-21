from __future__ import annotations


class PromptyError(Exception):
    def __init__(self, code, message, path="", details=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.path = path
        self.details = list(details or [])

    def to_dict(self):
        return {
            "code": self.code,
            "message": self.message,
            "path": self.path,
            "details": list(self.details),
        }
