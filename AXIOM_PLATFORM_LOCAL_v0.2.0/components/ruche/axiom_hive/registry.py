from __future__ import annotations

import copy
from typing import Any, Callable, Dict

from .common import digest
from .errors import HiveError


class BlueprintRegistry:
    def __init__(self) -> None:
        self._blueprints: Dict[str, Dict[str, Any]] = {}
        self._factories: Dict[str, Callable[..., Any]] = {}
        self._keys: Dict[str, bytes] = {}

    def register(self, blueprint: Dict[str, Any], factory: Callable[..., Any], authentication_key: bytes) -> None:
        required = {
            "schema_version", "blueprint_id", "blueprint_version", "agent_id", "agent_name",
            "agent_class", "mission", "accepts", "emits", "action_name", "allowed_recipient",
            "max_cycles", "verification_confidence_minimum",
        }
        if not isinstance(blueprint, dict) or set(blueprint) != required:
            raise HiveError("BLUEPRINT_CONTRACT_ERROR", "Blueprint fields are invalid")
        agent_id = blueprint["agent_id"]
        if not isinstance(agent_id, str) or not agent_id or agent_id in self._blueprints:
            raise HiveError("BLUEPRINT_ID_ERROR", "Agent identifier is invalid or duplicated", str(agent_id))
        if blueprint["schema_version"] != "0.1" or not isinstance(authentication_key, bytes) or len(authentication_key) < 16:
            raise HiveError("BLUEPRINT_SECURITY_ERROR", "Blueprint version or authentication key is invalid", agent_id)
        for field in ("accepts", "emits"):
            if not isinstance(blueprint[field], list) or not blueprint[field]:
                raise HiveError("BLUEPRINT_CONTRACT_ERROR", "%s must be non-empty" % field, agent_id)
        if not callable(factory):
            raise HiveError("AGENT_FACTORY_ERROR", "Agent factory is not callable", agent_id)
        self._blueprints[agent_id] = copy.deepcopy(blueprint)
        self._factories[agent_id] = factory
        self._keys[agent_id] = authentication_key

    def blueprint(self, agent_id: str) -> Dict[str, Any]:
        if agent_id not in self._blueprints:
            raise HiveError("AGENT_NOT_REGISTERED", "Agent is not registered", agent_id)
        return copy.deepcopy(self._blueprints[agent_id])

    def blueprint_digest(self, agent_id: str) -> str:
        return digest(self.blueprint(agent_id))

    def key(self, agent_id: str) -> bytes:
        if agent_id not in self._keys:
            raise HiveError("AUTHORITY_NOT_REGISTERED", "Message authority is not registered", agent_id)
        return self._keys[agent_id]

    def instantiate(self, agent_id: str):
        blueprint = self.blueprint(agent_id)
        instance = self._factories[agent_id](blueprint)
        if getattr(instance, "agent_id", None) != agent_id:
            raise HiveError("AGENT_IDENTITY_MISMATCH", "Instantiated agent identity differs from Blueprint", agent_id)
        return instance

    def register_system_authority(self, key: bytes) -> None:
        if not isinstance(key, bytes) or len(key) < 16:
            raise HiveError("BLUEPRINT_SECURITY_ERROR", "System authentication key is invalid")
        self._keys["HIVE_SYSTEM"] = key

    def agent_ids(self):
        return tuple(sorted(self._blueprints))
