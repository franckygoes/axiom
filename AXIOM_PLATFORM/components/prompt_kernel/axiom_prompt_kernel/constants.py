"""Load the versioned policy derived from AXIOM ELITE v1.4."""

from __future__ import annotations

import json
from pathlib import Path


POLICY_PATH = Path(__file__).resolve().parents[1] / "policies" / "axiom_elite_v1_4_policy.json"
POLICY = json.loads(POLICY_PATH.read_text(encoding="utf-8"))

ARCHITECTURE_VERSION = POLICY["architecture_version"]
KERNEL_VERSION = POLICY["kernel_version"]
INPUT_SCHEMA_VERSION = "0.1"
OUTPUT_SCHEMA_VERSION = "0.1"

RISK_WEIGHTS = dict(POLICY["risk_model"]["weights"])
RISK_BAND_DEFINITIONS = tuple(dict(item) for item in POLICY["risk_model"]["bands"])
RISK_CALIBRATION_STATE = POLICY["risk_model"]["calibration_state"]
STABILIZATION_RULES = frozenset(POLICY["risk_model"]["stabilization_rules"])

RISK_FACTOR_LABELS = {
    "consequence": "Consequence Risk",
    "ambiguity": "Ambiguity Risk",
    "constraint_density": "Constraint Density Risk",
    "domain_sensitivity": "Domain Sensitivity Risk",
    "irreversibility": "Irreversibility Risk",
    "verification_difficulty": "Verification Difficulty Risk",
}

RISK_BANDS = tuple(item["name"] for item in RISK_BAND_DEFINITIONS)
RISK_BAND_RANK = {name: index for index, name in enumerate(RISK_BANDS)}

DECISION_PRIORITY = list(POLICY["decision_priority"])

ADAPTATION_RANK = {name: index for index, name in enumerate(POLICY["adaptation"]["levels"])}
UNBENCHMARKED_MAX_ADAPTATION = POLICY["adaptation"]["maximum_unbenchmarked_level"]

ABSOLUTE_FORBIDDEN_MOVES = list(POLICY["absolute_forbidden_moves"])


def _validate_policy() -> None:
    if sum(RISK_WEIGHTS.values()) != 100:
        raise RuntimeError("AXIOM policy risk weights must sum to 100")
    if RISK_BANDS != ("MINIMAL", "LOW", "MODERATE", "HIGH", "CRITICAL"):
        raise RuntimeError("AXIOM policy risk bands are invalid or unordered")
    expected_minimum = 0
    for band in RISK_BAND_DEFINITIONS:
        if band["minimum"] != expected_minimum or band["maximum"] < band["minimum"]:
            raise RuntimeError("AXIOM policy risk bands must be contiguous")
        expected_minimum = band["maximum"] + 1
    if expected_minimum != 101:
        raise RuntimeError("AXIOM policy risk bands must cover scores 0 through 100")
    required_rules = {
        "rating_5_on_consequence_or_domain_forces_minimum_HIGH",
        "three_or_more_factors_at_4_force_STRICT",
        "high_ambiguity_and_verification_difficulty_forbid_free_adaptation",
        "high_irreversibility_requires_pre_emission_verification",
    }
    if not required_rules.issubset(STABILIZATION_RULES):
        raise RuntimeError("AXIOM policy is missing required stabilization rules")
    if UNBENCHMARKED_MAX_ADAPTATION not in ADAPTATION_RANK:
        raise RuntimeError("AXIOM policy adaptation cap is invalid")
    if POLICY["adaptation"]["a4_allowed"]:
        raise RuntimeError("AXIOM ELITE v1.4 forbids A4")


_validate_policy()
