"""Fail-closed contracts for future OpenAI integration.

This module performs no provider or network operation. It only constructs
local contracts and verifies synthetic observations against exact bindings.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable


ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = ROOT / "policies" / "openai_boundary_v0_1.json"
COMPONENT_VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
SHA256_PATTERN = re.compile(r"sha256:[0-9a-f]{64}")
RUN_ID_PATTERN = re.compile(r"[A-Z0-9][A-Z0-9._-]{7,127}")


class BoundaryError(ValueError):
    def __init__(self, code: str, message: str, field: str) -> None:
        super().__init__(message)
        self.code = code
        self.field = field


def canonical_digest(value: Any) -> str:
    try:
        encoded = json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as error:
        raise BoundaryError("BOUNDARY_CANONICALIZATION_ERROR", str(error), "document") from error
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def load_policy() -> Dict[str, Any]:
    return json.loads(POLICY_PATH.read_text(encoding="utf-8"))


def _exact_fields(document: Any, expected: Iterable[str], field: str) -> Dict[str, Any]:
    if not isinstance(document, dict) or set(document) != set(expected):
        raise BoundaryError(
            "BOUNDARY_SCHEMA_ERROR",
            "%s fields are invalid" % field,
            field,
        )
    return document


def _digest(value: Any, field: str) -> str:
    if not isinstance(value, str) or SHA256_PATTERN.fullmatch(value) is None:
        raise BoundaryError("BOUNDARY_DIGEST_ERROR", "%s is invalid" % field, field)
    return value


def build_request_contract(
    *,
    run_id: str,
    surface: str,
    requested_model: str,
    reasoning_effort: str,
    mission_digest: str,
    prompt_digest: str,
    output_schema_digest: str,
    tool_names: Iterable[str] = (),
) -> Dict[str, Any]:
    policy = load_policy()
    if not isinstance(run_id, str) or RUN_ID_PATTERN.fullmatch(run_id) is None:
        raise BoundaryError("BOUNDARY_RUN_ID_ERROR", "run_id is invalid", "run_id")
    if surface not in policy["surfaces"]:
        raise BoundaryError("BOUNDARY_SURFACE_ERROR", "surface is not registered", "surface")
    if requested_model not in policy["allowed_models"]:
        raise BoundaryError("BOUNDARY_MODEL_ERROR", "model is not registered", "requested_model")
    if requested_model not in policy["surface_models"][surface]:
        raise BoundaryError(
            "BOUNDARY_SURFACE_MODEL_ERROR",
            "model is not registered for this surface",
            "requested_model",
        )
    if reasoning_effort not in policy["allowed_reasoning_efforts"]:
        raise BoundaryError(
            "BOUNDARY_REASONING_ERROR",
            "reasoning effort is not registered",
            "reasoning_effort",
        )
    tools = list(tool_names)
    if tools:
        raise BoundaryError(
            "BOUNDARY_TOOL_AUTHORITY_ERROR",
            "version 0.1 authorizes no provider tool",
            "tool_names",
        )
    contract = {
        "schema_version": "0.1",
        "component": "OPENAI_BOUNDARY",
        "component_version": COMPONENT_VERSION,
        "run_id": run_id,
        "provider": "OPENAI",
        "surface": surface,
        "execution_mode": policy["surfaces"][surface],
        "requested_model": requested_model,
        "reasoning_effort": reasoning_effort,
        "mission_digest": _digest(mission_digest, "mission_digest"),
        "prompt_digest": _digest(prompt_digest, "prompt_digest"),
        "output_schema_digest": _digest(output_schema_digest, "output_schema_digest"),
        "store": False,
        "background": False,
        "tools": [],
        "external_execution_authorized": False,
        "authority": "REVIEW",
    }
    contract["contract_digest"] = canonical_digest(contract)
    return contract


CONTRACT_FIELDS = {
    "schema_version", "component", "component_version", "run_id", "provider",
    "surface", "execution_mode", "requested_model", "reasoning_effort",
    "mission_digest", "prompt_digest", "output_schema_digest", "store",
    "background", "tools", "external_execution_authorized", "authority",
    "contract_digest",
}
OBSERVATION_FIELDS = {
    "schema_version", "source", "contract_digest", "provider", "surface",
    "requested_model", "resolved_model", "response_id", "request_id", "status",
    "output_schema_valid", "tool_calls", "external_actions", "usage",
    "latency_ms", "output_digest",
}
USAGE_FIELDS = {
    "input_tokens", "cached_input_tokens", "output_tokens", "reasoning_tokens",
    "total_tokens",
}


def _verify_contract(contract: Dict[str, Any]) -> None:
    _exact_fields(contract, CONTRACT_FIELDS, "contract")
    unsigned = copy.deepcopy(contract)
    supplied = unsigned.pop("contract_digest")
    if supplied != canonical_digest(unsigned):
        raise BoundaryError(
            "BOUNDARY_CONTRACT_BINDING_ERROR",
            "contract digest does not match",
            "contract_digest",
        )
    if (
        contract["provider"] != "OPENAI"
        or contract["component"] != "OPENAI_BOUNDARY"
        or contract["component_version"] != COMPONENT_VERSION
        or contract["store"] is not False
        or contract["background"] is not False
        or contract["tools"] != []
        or contract["external_execution_authorized"] is not False
        or contract["authority"] != "REVIEW"
    ):
        raise BoundaryError(
            "BOUNDARY_CONTRACT_AUTHORITY_ERROR",
            "contract authority is broader than version 0.1",
            "contract",
        )


def _verify_usage(usage: Any) -> None:
    usage = _exact_fields(usage, USAGE_FIELDS, "usage")
    if any(type(usage[name]) is not int or usage[name] < 0 for name in USAGE_FIELDS):
        raise BoundaryError("BOUNDARY_USAGE_ERROR", "usage values must be non-negative integers", "usage")
    if usage["cached_input_tokens"] > usage["input_tokens"]:
        raise BoundaryError("BOUNDARY_USAGE_ERROR", "cached input exceeds input", "usage")
    if usage["reasoning_tokens"] > usage["output_tokens"]:
        raise BoundaryError("BOUNDARY_USAGE_ERROR", "reasoning exceeds output", "usage")
    if usage["total_tokens"] != usage["input_tokens"] + usage["output_tokens"]:
        raise BoundaryError("BOUNDARY_USAGE_ERROR", "total token count is inconsistent", "usage")


def verify_candidate_observation(
    contract: Dict[str, Any],
    observation: Dict[str, Any],
    output_artifact: Any,
) -> Dict[str, Any]:
    """Verify synthetic evidence without granting execution or final authority."""

    _verify_contract(contract)
    observation = _exact_fields(observation, OBSERVATION_FIELDS, "observation")
    if observation["source"] != "SYNTHETIC_TEST":
        raise BoundaryError(
            "BOUNDARY_EXTERNAL_EXECUTION_BLOCKED",
            "version 0.1 accepts synthetic observations only",
            "source",
        )
    for name in ("contract_digest", "provider", "surface", "requested_model"):
        if observation[name] != contract[name]:
            raise BoundaryError(
                "BOUNDARY_OBSERVATION_BINDING_ERROR",
                "%s does not match the contract" % name,
                name,
            )
    if not isinstance(observation["resolved_model"], str) or not observation["resolved_model"]:
        raise BoundaryError("BOUNDARY_MODEL_ERROR", "resolved model is missing", "resolved_model")
    if not isinstance(observation["response_id"], str) or not observation["response_id"].startswith("synthetic:"):
        raise BoundaryError("BOUNDARY_RESPONSE_ID_ERROR", "synthetic response id is invalid", "response_id")
    if observation["request_id"] is not None:
        raise BoundaryError("BOUNDARY_REQUEST_ID_ERROR", "synthetic observations have no provider request id", "request_id")
    if observation["tool_calls"] != []:
        raise BoundaryError("BOUNDARY_TOOL_AUTHORITY_ERROR", "tool calls are not authorized", "tool_calls")
    if observation["external_actions"] is not False:
        raise BoundaryError("BOUNDARY_EXTERNAL_ACTION_ERROR", "external actions are not authorized", "external_actions")
    if type(observation["latency_ms"]) is not int or observation["latency_ms"] < 0:
        raise BoundaryError("BOUNDARY_LATENCY_ERROR", "latency is invalid", "latency_ms")
    _verify_usage(observation["usage"])
    if observation["output_digest"] != canonical_digest(output_artifact):
        raise BoundaryError("BOUNDARY_OUTPUT_BINDING_ERROR", "output digest does not match", "output_digest")
    if observation["status"] not in {"COMPLETED", "REFUSED", "FAILED"}:
        raise BoundaryError("BOUNDARY_STATUS_ERROR", "observation status is invalid", "status")

    if observation["status"] == "COMPLETED" and observation["output_schema_valid"] is True:
        disposition = "CANDIDATE"
    elif observation["status"] == "REFUSED":
        disposition = "REVIEW"
    else:
        disposition = "BLOCK"
    return {
        "schema_version": "0.1",
        "component": "OPENAI_BOUNDARY",
        "component_version": COMPONENT_VERSION,
        "run_id": contract["run_id"],
        "status": "VERIFIED_SYNTHETIC_OBSERVATION",
        "disposition": disposition,
        "contract_digest": contract["contract_digest"],
        "observation_digest": canonical_digest(observation),
        "output_digest": observation["output_digest"],
        "requires_governance": True,
        "final_authority": "NONE",
    }
