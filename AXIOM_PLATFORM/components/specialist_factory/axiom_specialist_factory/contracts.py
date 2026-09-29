from __future__ import annotations

import copy
from typing import Any, Dict, Iterable, List

from .errors import FactoryError


UNCERTAINTY_STATES = {"UNKNOWN", "CONTRADICTORY", "MISSING"}
RISK_LEVELS = {"LOW", "MEDIUM", "HIGH"}
HEX_DIGITS = set("0123456789abcdef")


def _object(value: Any, path: str) -> Dict[str, Any]:
    if not isinstance(value, dict):
        raise FactoryError("TYPE_ERROR", "Expected an object", path)
    return dict(value)


def _fields(value: Dict[str, Any], required: Iterable[str], path: str) -> None:
    expected = set(required)
    missing = sorted(expected - set(value))
    extra = sorted(set(value) - expected)
    if missing:
        raise FactoryError("MISSING_FIELD", "Required fields are missing: %s" % missing, path)
    if extra:
        raise FactoryError("UNKNOWN_FIELD", "Unknown fields are forbidden: %s" % extra, path)


def _string(value: Any, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise FactoryError("VALUE_ERROR", "Expected a non-empty string", path)
    return value.strip()


def _boolean(value: Any, path: str) -> bool:
    if not isinstance(value, bool):
        raise FactoryError("TYPE_ERROR", "Expected a boolean", path)
    return value


def _strings(value: Any, path: str, nonempty: bool = True) -> List[str]:
    if not isinstance(value, list):
        raise FactoryError("TYPE_ERROR", "Expected an array", path)
    result = [_string(item, "%s[%d]" % (path, index)) for index, item in enumerate(value)]
    if nonempty and not result:
        raise FactoryError("VALUE_ERROR", "Expected at least one item", path)
    if len(result) != len(set(result)):
        raise FactoryError("DUPLICATE_VALUE", "Duplicate values are forbidden", path)
    return result


def _digest(value: Any, path: str) -> str:
    result = _string(value, path).lower()
    if (
        not result.startswith("sha256:")
        or len(result) != 71
        or any(character not in HEX_DIGITS for character in result[7:])
    ):
        raise FactoryError("DIGEST_ERROR", "Expected a canonical sha256 digest", path)
    return result


def _authorized_inputs(value: Any) -> List[Dict[str, str]]:
    if not isinstance(value, list) or not value:
        raise FactoryError("TYPE_ERROR", "Expected a non-empty array", "authorized_inputs")
    result = []
    identifiers = set()
    for index, raw in enumerate(value):
        path = "authorized_inputs[%d]" % index
        item = _object(raw, path)
        _fields(item, ("input_id", "content_digest"), path)
        identifier = _string(item["input_id"], path + ".input_id")
        if identifier in identifiers:
            raise FactoryError("DUPLICATE_ID", "Identifiers must be unique", path)
        identifiers.add(identifier)
        result.append({
            "input_id": identifier,
            "content_digest": _digest(item["content_digest"], path + ".content_digest"),
        })
    return result


def _records(value: Any, path: str, fields: Iterable[str]) -> List[Dict[str, Any]]:
    if not isinstance(value, list):
        raise FactoryError("TYPE_ERROR", "Expected an array", path)
    result = []
    identifiers = set()
    for index, raw in enumerate(value):
        item_path = "%s[%d]" % (path, index)
        item = _object(raw, item_path)
        _fields(item, fields, item_path)
        identifier = _string(item["id"], item_path + ".id")
        if identifier in identifiers:
            raise FactoryError("DUPLICATE_ID", "Identifiers must be unique", item_path)
        identifiers.add(identifier)
        result.append(item)
    return result


def normalize_mission_contract(document: Any) -> Dict[str, Any]:
    source = _object(document, "mission_contract")
    fields = (
        "schema_version", "mission_id", "mission_profile", "objective",
        "authorized_inputs", "constraints", "expected_evidence", "uncertainties",
        "risk_inputs", "execution_boundaries", "human_gate_available",
    )
    _fields(source, fields, "mission_contract")
    if source["schema_version"] != "0.1":
        raise FactoryError("SCHEMA_VERSION_ERROR", "Unsupported Mission Contract schema", "schema_version")

    uncertainties = []
    for index, item in enumerate(_records(
        source["uncertainties"], "uncertainties", ("id", "statement", "state")
    )):
        path = "uncertainties[%d]" % index
        state = _string(item["state"], path + ".state").upper()
        if state not in UNCERTAINTY_STATES:
            raise FactoryError("ENUM_ERROR", "Unknown uncertainty state", path + ".state")
        uncertainties.append({
            "id": _string(item["id"], path + ".id"),
            "statement": _string(item["statement"], path + ".statement"),
            "state": state,
        })

    risks = []
    for index, item in enumerate(_records(
        source["risk_inputs"], "risk_inputs", ("id", "description", "severity")
    )):
        path = "risk_inputs[%d]" % index
        severity = _string(item["severity"], path + ".severity").upper()
        if severity not in RISK_LEVELS:
            raise FactoryError("ENUM_ERROR", "Unknown risk severity", path + ".severity")
        risks.append({
            "id": _string(item["id"], path + ".id"),
            "description": _string(item["description"], path + ".description"),
            "severity": severity,
        })

    boundaries = _object(source["execution_boundaries"], "execution_boundaries")
    boundary_fields = ("network", "external_actions", "governance_modification", "dynamic_capabilities")
    _fields(boundaries, boundary_fields, "execution_boundaries")
    normalized_boundaries = {
        field: _boolean(boundaries[field], "execution_boundaries." + field)
        for field in boundary_fields
    }

    return copy.deepcopy({
        "schema_version": "0.1",
        "mission_id": _string(source["mission_id"], "mission_id"),
        "mission_profile": _string(source["mission_profile"], "mission_profile"),
        "objective": _string(source["objective"], "objective"),
        "authorized_inputs": _authorized_inputs(source["authorized_inputs"]),
        "constraints": _strings(source["constraints"], "constraints"),
        "expected_evidence": _strings(source["expected_evidence"], "expected_evidence"),
        "uncertainties": uncertainties,
        "risk_inputs": risks,
        "execution_boundaries": normalized_boundaries,
        "human_gate_available": _boolean(source["human_gate_available"], "human_gate_available"),
    })
