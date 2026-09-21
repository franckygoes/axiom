"""AXIOM ELITE v1.4 six-factor risk scoring."""

from __future__ import annotations

from typing import Any, Dict, List

from .constants import (
    RISK_BAND_DEFINITIONS,
    RISK_BAND_RANK,
    RISK_CALIBRATION_STATE,
    RISK_FACTOR_LABELS,
    RISK_WEIGHTS,
)


def base_band(score: int) -> str:
    for band in RISK_BAND_DEFINITIONS:
        if band["minimum"] <= score <= band["maximum"]:
            return str(band["name"])
    raise ValueError("Risk score is outside the policy bands: %s" % score)


def _maximum_band(first: str, second: str) -> str:
    return first if RISK_BAND_RANK[first] >= RISK_BAND_RANK[second] else second


def calculate_risk(risk_inputs: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    contributions: Dict[str, int] = {}
    drivers: List[Dict[str, Any]] = []
    score = 0
    for factor, weight in RISK_WEIGHTS.items():
        rating = int(risk_inputs[factor]["rating"])
        contribution = rating * weight // 5
        contributions[factor] = contribution
        score += contribution
        drivers.append(
            {
                "factor": factor,
                "label": RISK_FACTOR_LABELS[factor],
                "rating": rating,
                "weight": weight,
                "contribution": contribution,
                "rationale": risk_inputs[factor]["rationale"],
            }
        )

    initial_band = base_band(score)
    effective_band = initial_band
    overrides: List[str] = []
    consequence = risk_inputs["consequence"]["rating"]
    domain = risk_inputs["domain_sensitivity"]["rating"]
    if consequence == 5 or domain == 5:
        effective_band = _maximum_band(effective_band, "HIGH")
        overrides.append("rating_5_on_consequence_or_domain_forces_minimum_HIGH")
    if sum(1 for item in risk_inputs.values() if item["rating"] >= 4) >= 3:
        overrides.append("three_or_more_factors_at_4_force_STRICT")
    if risk_inputs["ambiguity"]["rating"] >= 4 and risk_inputs["verification_difficulty"]["rating"] >= 4:
        overrides.append("high_ambiguity_and_verification_difficulty_forbid_free_adaptation")
    if risk_inputs["irreversibility"]["rating"] >= 4:
        overrides.append("high_irreversibility_requires_pre_emission_verification")

    drivers.sort(key=lambda item: (-item["contribution"], -item["rating"], item["factor"]))
    return {
        "model": "AXIOM_ELITE_V1_4_SIX_FACTORS",
        "score": score,
        "base_band": initial_band,
        "risk_band": effective_band,
        "factor_contributions": contributions,
        "risk_drivers": drivers,
        "stabilization_overrides": overrides,
        "calibration_state": RISK_CALIBRATION_STATE,
    }
