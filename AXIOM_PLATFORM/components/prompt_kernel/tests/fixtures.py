"""Reusable valid AXIOM Prompt Contract fixtures."""

from __future__ import annotations

import copy
from typing import Any, Dict


def valid_input() -> Dict[str, Any]:
    return {
        "schema_version": "0.1",
        "request_id": "REQ-001",
        "prompt_contract": {
            "context": "Local synthetic demonstration with no external publication.",
            "role": "Controlled documentation builder",
            "task": "Produce a local structured note from synthetic inputs.",
            "task_type": "DOCUMENT_GENERATION",
            "subobjectives": ["Preserve source facts", "Expose declared limits"],
            "output_contract": {
                "type": "markdown_document",
                "required_sections": ["Summary", "Evidence", "Limits"],
            },
            "constraints": [
                {"id": "HC-001", "kind": "hard", "text": "Do not invent facts."},
                {"id": "SC-001", "kind": "soft", "text": "Keep the note concise."},
                {"id": "ST-001", "kind": "style", "text": "Use plain language."},
            ],
            "success_criteria": [
                "All required sections are present.",
                "Every factual claim is tied to supplied evidence.",
            ],
            "uncertainties": [],
            "declared_conflicts": [],
            "allowed_actions": ["READ_SYNTHETIC_INPUT", "GENERATE_LOCAL_DRAFT"],
            "forbidden_actions": ["PUBLISH_EXTERNAL"],
            "stop_conditions": ["Objective reached", "Contract violation", "External interruption"],
            "verification_requirements": ["Validate output structure", "Check claims against evidence"],
            "escalation_rules": ["Escalate on blocking ambiguity", "Escalate on critical conflict"],
            "expected_evidence": ["Synthetic source identifiers"],
            "trace_level": "STANDARD",
        },
        "risk_inputs": {
            "consequence": {"rating": 1, "rationale": "Local synthetic note."},
            "ambiguity": {"rating": 0, "rationale": "Task and contract are explicit."},
            "constraint_density": {"rating": 1, "rationale": "Three compatible constraints."},
            "domain_sensitivity": {"rating": 0, "rationale": "No sensitive domain."},
            "irreversibility": {"rating": 0, "rationale": "Local output can be discarded."},
            "verification_difficulty": {"rating": 1, "rationale": "Small synthetic evidence set."},
        },
        "execution_context": {
            "preferred_mode": "AUTO",
            "adaptive_justification": "",
            "requested_adaptation_level": "A0",
            "adaptation_required": False,
            "external_release": False,
            "automated_downstream": False,
            "formal_output": False,
            "human_gate_available": False,
        },
    }


def clone() -> Dict[str, Any]:
    return copy.deepcopy(valid_input())
