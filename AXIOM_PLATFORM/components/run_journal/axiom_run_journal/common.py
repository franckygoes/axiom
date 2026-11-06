from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any, Dict


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def digest(value: Any) -> str:
    return "sha256:" + hashlib.sha256(canonical_bytes(value)).hexdigest()


def file_digest(value: bytes) -> str:
    return "sha256:" + hashlib.sha256(value).hexdigest()


def validate_key(key: bytes) -> bytes:
    if not isinstance(key, bytes) or len(key) < 16:
        raise ValueError("Journal authentication key must contain at least 16 bytes")
    return key


def sign_record(document: Dict[str, Any], key: bytes) -> Dict[str, Any]:
    validate_key(key)
    if not isinstance(document, dict) or "record_digest" in document or "auth_tag" in document:
        raise ValueError("Unsigned record fields are invalid")
    value = dict(document)
    record_digest = digest(value)
    auth = hmac.new(key, record_digest.encode("ascii"), hashlib.sha256).hexdigest()
    return {**value, "record_digest": record_digest, "auth_tag": "hmac-sha256:" + auth}


def verify_record(document: Any, key: bytes) -> bool:
    try:
        validate_key(key)
        if not isinstance(document, dict):
            return False
        expected_fields = {"record_digest", "auth_tag"}
        if not expected_fields.issubset(document):
            return False
        unsigned = {key_name: value for key_name, value in document.items() if key_name not in expected_fields}
        expected_digest = digest(unsigned)
        expected_auth = "hmac-sha256:" + hmac.new(
            key, expected_digest.encode("ascii"), hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(document["record_digest"], expected_digest) and hmac.compare_digest(
            document["auth_tag"], expected_auth
        )
    except (TypeError, ValueError):
        return False
