from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Dict


ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ["NOMINAL", "AMBIGUOUS", "CONTRADICTION", "TAMPER"]
PROFILE_FIELDS = {
    "profile_id", "domain", "input_mode", "allowed_actions", "forbidden_actions",
    "required_scenarios", "safety_boundary",
}


class MissionRegistryError(Exception):
    pass


def load_registry() -> Dict[str, Any]:
    return json.loads((ROOT / "policies/mission_registry_v0_1.json").read_text(encoding="utf-8"))


def validate_registry(document: Any) -> Dict[str, Any]:
    if not isinstance(document, dict) or set(document) != {
        "schema_version", "registry_id", "registry_version", "dynamic_profiles_allowed",
        "external_actions_allowed", "profiles",
    }:
        raise MissionRegistryError("Mission registry fields are invalid")
    if document["schema_version"] != "0.1" or document["registry_version"] != "0.1.0":
        raise MissionRegistryError("Mission registry version is invalid")
    if document["dynamic_profiles_allowed"] is not False or document["external_actions_allowed"] is not False:
        raise MissionRegistryError("Mission registry authority is too open")
    profiles = document["profiles"]
    if not isinstance(profiles, list) or len(profiles) != 4:
        raise MissionRegistryError("Exactly four v0.1 profiles are required")
    identifiers = []
    for profile in profiles:
        if not isinstance(profile, dict) or set(profile) != PROFILE_FIELDS:
            raise MissionRegistryError("Mission profile fields are invalid")
        if any(not isinstance(profile[field], str) or not profile[field].strip() for field in (
            "profile_id", "domain", "input_mode", "safety_boundary"
        )):
            raise MissionRegistryError("Mission profile strings are invalid")
        if profile["allowed_actions"] != ["ANALYZE_LOCAL_EVIDENCE"]:
            raise MissionRegistryError("Mission profile action set is invalid")
        if not isinstance(profile["forbidden_actions"], list) or not profile["forbidden_actions"]:
            raise MissionRegistryError("Mission profile must declare forbidden actions")
        if profile["required_scenarios"] != SCENARIOS:
            raise MissionRegistryError("Mission profile scenario proof set is incomplete")
        identifiers.append(profile["profile_id"])
    if len(identifiers) != len(set(identifiers)):
        raise MissionRegistryError("Mission profile identifiers are duplicated")
    return copy.deepcopy(document)


def get_profile(profile_id: str, registry: Dict[str, Any] | None = None) -> Dict[str, Any]:
    source = validate_registry(registry or load_registry())
    for profile in source["profiles"]:
        if profile["profile_id"] == profile_id:
            return copy.deepcopy(profile)
    raise MissionRegistryError("Mission profile is not registered: %s" % profile_id)
