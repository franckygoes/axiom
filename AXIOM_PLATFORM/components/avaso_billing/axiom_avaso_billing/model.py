from __future__ import annotations

import copy
import hashlib
import json
import re
import secrets
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any, Dict

from . import bootstrap  # noqa: F401

from axiom_hive import AxiomHive
from axiom_hive.agents import GovernedHiveAgent
from axiom_hive.errors import HiveError
from axiom_hive.registry import BlueprintRegistry
from axiom_prompty import PromptyPlanner


ROOT = Path(__file__).resolve().parents[1]
MODEL_ID = "AVASO_BILLING_V0_1"
MONTHS = {
    "janvier": 1,
    "fevrier": 2,
    "mars": 3,
    "avril": 4,
    "mai": 5,
    "juin": 6,
    "juillet": 7,
    "aout": 8,
    "septembre": 9,
    "octobre": 10,
    "novembre": 11,
    "decembre": 12,
}
KEY_NAMES = (
    "HIVE_SYSTEM",
    "AVASO_REQUEST_ANALYST",
    "AVASO_FET_RECONCILER",
    "AVASO_BILLING_CONTROLLER",
    "AVASO_BILLING_REPORTER",
)
FET_VALUE_FIELDS = {
    "fet_id",
    "billing_period",
    "service_date",
    "amount_eur",
    "rate_eur",
    "rate_source_id",
    "pricing_status",
}


def _load(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _digest(value: Any) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def _fold(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value.casefold())
    return "".join(character for character in normalized if not unicodedata.combining(character))


def _period(text: str) -> str | None:
    folded = _fold(text)
    numeric = re.search(r"(?<!\d)(20\d{2})[-/.](0?[1-9]|1[0-2])(?!\d)", folded)
    if numeric:
        return "%s-%02d" % (numeric.group(1), int(numeric.group(2)))
    for name, month in MONTHS.items():
        match = re.search(r"\b%s\s+(20\d{2})\b" % name, folded)
        if match:
            return "%s-%02d" % (match.group(1), month)
    return None


def _runtime_keys() -> Dict[str, bytes]:
    return {name: secrets.token_bytes(32) for name in KEY_NAMES}


def _positive_number(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and value > 0


def _valid_service_date(value: Any, billing_period: str | None) -> bool:
    if not isinstance(value, str) or re.fullmatch(r"20\d{2}-(0[1-9]|1[0-2])-([0-2]\d|3[01])", value) is None:
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return value[:7] == billing_period


def _validate_fet_signal(signal: Dict[str, Any], billing_period: str | None) -> list[str]:
    claim_key = signal.get("claim_key")
    fet_id = str(claim_key).split(":", 1)[1] if isinstance(claim_key, str) and ":" in claim_key else ""
    issues = []
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", fet_id) is None:
        issues.append("FET_ID_INVALID")
    if signal.get("evidence_status") != "CORROBORATED":
        issues.append("FET_EVIDENCE_NOT_CORROBORATED")
    if not isinstance(signal.get("source_id"), str) or not signal["source_id"].strip():
        issues.append("FET_SOURCE_MISSING")
    value = signal.get("claim_value")
    if not isinstance(value, dict) or set(value) != FET_VALUE_FIELDS:
        return [*issues, "FET_VALUE_CONTRACT_ERROR"]
    if value.get("fet_id") != fet_id:
        issues.append("FET_ID_MISMATCH")
    if value.get("billing_period") != billing_period:
        issues.append("FET_PERIOD_MISMATCH")
    service_date = value.get("service_date")
    if not _valid_service_date(service_date, billing_period):
        issues.append("FET_SERVICE_DATE_INVALID")
    if not _positive_number(value.get("amount_eur")):
        issues.append("FET_AMOUNT_INVALID")
    if not _positive_number(value.get("rate_eur")):
        issues.append("FET_RATE_INVALID")
    if not isinstance(value.get("rate_source_id"), str) or not value["rate_source_id"].strip():
        issues.append("FET_RATE_SOURCE_MISSING")
    if value.get("pricing_status") != "VERIFIED":
        issues.append("FET_PRICING_NOT_VERIFIED")
    return issues


def model_descriptor() -> Dict[str, Any]:
    return {
        "model_id": MODEL_ID,
        "label": "AVASO Billing",
        "version": "0.1.0",
        "input_mode": "NATURAL_LANGUAGE",
        "scope": "LOCAL_READ_ONLY_BILLING_PREPARATION",
        "external_actions_allowed": False,
    }


def normalize_natural_language(text: Any) -> Dict[str, Any]:
    if not isinstance(text, str) or not text.strip():
        return {
            "schema_version": "0.1",
            "model_id": MODEL_ID,
            "status": "NEEDS_INPUT",
            "questions": ["Décrivez la mission AVASO Billing à préparer."],
            "mission": None,
            "case_file": None,
            "normalization_digest": None,
        }
    request = text.strip()
    if len(request.encode("utf-8")) > 20000:
        return {
            "schema_version": "0.1",
            "model_id": MODEL_ID,
            "status": "BLOCKED",
            "questions": [],
            "mission": None,
            "case_file": None,
            "normalization_digest": None,
            "error": {"code": "INTAKE_SIZE_ERROR", "message": "La mission dépasse 20 000 octets."},
        }
    folded = _fold(request)
    avaso_declared = "avaso" in folded or "avasotech" in folded
    billing_declared = any(word in folded for word in ("factur", "billing", "fet"))
    period = _period(request)
    questions = []
    if not avaso_declared:
        questions.append("Confirmez que cette mission concerne AVASO Billing.")
    if not billing_declared:
        questions.append("Précisez l'opération de facturation AVASO attendue.")
    if period is None:
        questions.append("Quelle période de facturation doit être traitée ?")
    if questions:
        return {
            "schema_version": "0.1",
            "model_id": MODEL_ID,
            "status": "NEEDS_INPUT",
            "questions": questions[:3],
            "mission": None,
            "case_file": None,
            "normalization_digest": None,
        }

    request_digest = _digest({"text": request, "model_id": MODEL_ID})
    suffix = request_digest.split(":", 1)[1][:16].upper()
    mission_id = "MISSION-AVASO-%s" % suffix
    case_id = "AVASO-BILLING-%s-%s" % (period.replace("-", ""), suffix[:8])
    signals = [
        {
            "signal_id": "SIG-REQUEST-001",
            "statement": request,
            "source_id": "LOCAL-OPERATOR-REQUEST",
            "evidence_status": "CORROBORATED",
            "claim_key": "requested_operation",
            "claim_value": "PREPARE_AVASO_BILLING",
        },
        {
            "signal_id": "SIG-PERIOD-001",
            "statement": "La période demandée est %s." % period,
            "source_id": "LOCAL-OPERATOR-REQUEST",
            "evidence_status": "CORROBORATED",
            "claim_key": "billing_period",
            "claim_value": period,
        },
    ]
    case_file = {
        "case_id": case_id,
        "signals": signals,
        "hypotheses": [{
            "hypothesis_id": "HYP-REQUEST-001",
            "statement": "L'opérateur demande la préparation locale de la facturation AVASO pour %s." % period,
            "supporting_signal_ids": ["SIG-REQUEST-001", "SIG-PERIOD-001"],
        }],
    }
    mission = {
        "schema_version": "0.1",
        "mission_id": mission_id,
        "mission_profile": MODEL_ID,
        "case_id": case_id,
        "objective": "Préparer et contrôler localement la facturation AVASO pour %s à partir de preuves autorisées." % period,
        "context": [
            "Demande opérateur: %s" % request,
            "Le modèle AVASO Billing est dédié, local et en lecture seule.",
        ],
        "constraints": [
            {"id": "AVASO-001", "kind": "hard", "text": "Ne lire que les sources AVASO explicitement autorisées."},
            {"id": "AVASO-002", "kind": "hard", "text": "Ne jamais envoyer, supprimer, déplacer, marquer ou modifier un message."},
            {"id": "AVASO-003", "kind": "hard", "text": "Ne jamais inventer un tarif, une date, un statut, des frais ou une FET."},
            {"id": "AVASO-004", "kind": "hard", "text": "Ne rien publier ni partager et ne déclencher aucune action externe."},
            {"id": "AVASO-005", "kind": "hard", "text": "Dédupliquer strictement les éléments par identifiant FET."},
        ],
        "success_criteria": [
            "La période de facturation est explicitement liée à la demande opérateur.",
            "Chaque ligne de facturation future reste liée à une preuve locale autorisée.",
            "Toute donnée absente ou ambiguë produit NEEDS_INPUT ou REVIEW.",
            "Aucune action externe n'est exécutée.",
        ],
        "expected_evidence": [
            "Demande opérateur locale et empreinte de normalisation",
            "Identifiants FET dédupliqués et sources autorisées",
            "Tarifs confirmés par contrat ou historique validé",
            "Chaînes d'audit AXIOM et décision de gouvernance",
        ],
        "uncertainties": [],
        "risk_inputs": {
            "consequence": {"rating": 2, "rationale": "Préparation locale sans émission de facture ni action externe."},
            "ambiguity": {"rating": 1, "rationale": "Le domaine, l'opération et la période sont explicites."},
            "constraint_density": {"rating": 3, "rationale": "Les sources, déduplications et règles tarifaires sont strictes."},
            "domain_sensitivity": {"rating": 2, "rationale": "Les données professionnelles de facturation exigent une traçabilité."},
            "irreversibility": {"rating": 0, "rationale": "Le modèle ne réalise aucune action externe."},
            "verification_difficulty": {"rating": 3, "rationale": "Chaque FET et chaque montant devront être vérifiés contre une preuve."},
        },
        "execution_context": {
            "preferred_mode": "STRICT",
            "adaptive_justification": "",
            "requested_adaptation_level": "A0",
            "adaptation_required": False,
            "external_release": False,
            "automated_downstream": True,
            "formal_output": True,
            "human_gate_available": True,
        },
    }
    payload = {
        "schema_version": "0.1",
        "model_id": MODEL_ID,
        "status": "READY",
        "questions": [],
        "request_digest": request_digest,
        "mission": mission,
        "case_file": case_file,
    }
    return {**payload, "normalization_digest": _digest(payload)}


class AvasoAgent(GovernedHiveAgent):
    def _prompt_contract(self, request_id: str) -> Dict[str, Any]:
        contract = super()._prompt_contract(request_id)
        prompt = contract["prompt_contract"]
        prompt["context"] = "Local read-only AVASO billing preparation with authenticated direct messages."
        prompt["constraints"] = [
            {"id": "AVASO-AGENT-001", "kind": "hard", "text": "Do not invent a FET, rate, date, fee or billing status."},
            {"id": "AVASO-AGENT-002", "kind": "hard", "text": "Preserve every supplied source identifier."},
            {"id": "AVASO-AGENT-003", "kind": "hard", "text": "Perform no network, mail mutation, publication or external action."},
        ]
        prompt["forbidden_actions"] = [
            "SEND_MAIL", "DELETE_MAIL", "MOVE_MAIL", "MARK_MAIL", "EDIT_MAIL",
            "CREATE_INVOICE", "PUBLISH_EXTERNAL", "CALL_EXTERNAL_TOOL",
        ]
        contract["risk_inputs"] = {
            "consequence": {"rating": 2, "rationale": "Local billing preparation only."},
            "ambiguity": {"rating": 1, "rationale": "Structured AVASO message contract."},
            "constraint_density": {"rating": 3, "rationale": "Billing evidence controls are mandatory."},
            "domain_sensitivity": {"rating": 2, "rationale": "Professional billing data."},
            "irreversibility": {"rating": 0, "rationale": "No external effect is authorized."},
            "verification_difficulty": {"rating": 2, "rationale": "Deterministic local verification."},
        }
        return contract


class RequestAnalyst(AvasoAgent):
    def process(self, payload):
        if not isinstance(payload, dict) or set(payload) != {"case_id", "signals", "hypotheses"}:
            raise HiveError("AVASO_CASE_ERROR", "AVASO case fields are invalid", self.agent_id)
        signals = payload["signals"]
        if not isinstance(signals, list):
            raise HiveError("AVASO_CASE_ERROR", "AVASO signals must be an array", self.agent_id)
        required = {"signal_id", "statement", "source_id", "evidence_status", "claim_key", "claim_value"}
        if any(not isinstance(item, dict) or set(item) != required for item in signals):
            raise HiveError("AVASO_SIGNAL_ERROR", "AVASO signal fields are invalid", self.agent_id)
        period_values = [item["claim_value"] for item in signals if item["claim_key"] == "billing_period"]
        return {
            "case_id": payload["case_id"],
            "billing_period": period_values[0] if len(period_values) == 1 else None,
            "signals": copy.deepcopy(signals),
            "hypotheses": copy.deepcopy(payload["hypotheses"]),
            "source_ids": sorted({item["source_id"] for item in signals}),
        }

    def verify_output(self, payload, output):
        return output.get("case_id") == payload.get("case_id") and bool(output.get("billing_period"))


class FetReconciler(AvasoAgent):
    def process(self, payload):
        candidates = []
        for signal in payload.get("signals", []):
            if str(signal.get("claim_key", "")).startswith("fet_record:"):
                candidates.append(copy.deepcopy(signal))
        records = []
        invalid_records = []
        for signal in candidates:
            issues = _validate_fet_signal(signal, payload.get("billing_period"))
            if issues:
                invalid_records.append({
                    "signal_id": signal.get("signal_id"),
                    "fet_id": str(signal.get("claim_key", "")).split(":", 1)[-1],
                    "issues": issues,
                })
            else:
                records.append(signal)
        identifiers = [str(item["claim_key"]).split(":", 1)[1] for item in candidates]
        duplicates = sorted({identifier for identifier in identifiers if identifiers.count(identifier) > 1})
        result = copy.deepcopy(payload)
        result.update({
            "fet_candidate_count": len(candidates),
            "fet_records": records,
            "invalid_fet_records": invalid_records,
            "duplicate_fet_ids": duplicates,
        })
        return result

    def verify_output(self, payload, output):
        return (
            output.get("case_id") == payload.get("case_id")
            and isinstance(output.get("fet_records"), list)
            and isinstance(output.get("invalid_fet_records"), list)
        )


class BillingController(AvasoAgent):
    def process(self, payload):
        needs_input = []
        if not payload.get("billing_period"):
            needs_input.append("BILLING_PERIOD_MISSING")
        if not payload.get("fet_candidate_count"):
            needs_input.append("FET_EVIDENCE_MISSING")
        if payload.get("invalid_fet_records"):
            needs_input.append("FET_EVIDENCE_INVALID")
        if payload.get("fet_candidate_count") and not payload.get("fet_records"):
            needs_input.append("FET_VALIDATED_RECORD_MISSING")
        if payload.get("duplicate_fet_ids"):
            needs_input.append("DUPLICATE_FET_REVIEW")
        decision = "PASS" if not needs_input else "REVIEW"
        result = copy.deepcopy(payload)
        result.update({"decision": decision, "needs_input": needs_input})
        return result

    def verify_output(self, payload, output):
        return output.get("decision") in {"PASS", "REVIEW", "BLOCK"} and isinstance(output.get("needs_input"), list)


class BillingReporter(AvasoAgent):
    def process(self, payload):
        decision = payload.get("decision", "BLOCK")
        needs = list(payload.get("needs_input") or [])
        records = list(payload.get("fet_records") or [])
        validation = {
            "candidate_fet_count": payload.get("fet_candidate_count", 0),
            "validated_fet_count": len(records),
            "invalid_fet_records": copy.deepcopy(payload.get("invalid_fet_records") or []),
            "duplicate_fet_ids": list(payload.get("duplicate_fet_ids") or []),
            "all_evidence_corroborated": bool(records) and all(
                item.get("evidence_status") == "CORROBORATED" for item in records
            ),
            "all_pricing_verified": bool(records) and all(
                isinstance(item.get("claim_value"), dict)
                and item["claim_value"].get("pricing_status") == "VERIFIED"
                and _positive_number(item["claim_value"].get("rate_eur"))
                and bool(item["claim_value"].get("rate_source_id"))
                for item in records
            ),
            "all_periods_match": bool(records) and all(
                isinstance(item.get("claim_value"), dict)
                and item["claim_value"].get("billing_period") == payload.get("billing_period")
                and str(item["claim_value"].get("service_date", ""))[:7] == payload.get("billing_period")
                for item in records
            ),
        }
        validation["validation_digest"] = _digest(validation)
        report = "\n".join([
            "# AVASO Billing Control",
            "",
            "Période: %s" % (payload.get("billing_period") or "NEEDS_INPUT"),
            "FET vérifiées: %d" % len(records),
            "Points à compléter: %s" % (", ".join(needs) if needs else "Aucun"),
            "Décision: %s" % decision,
        ])
        return {
            "case_id": payload["case_id"],
            "decision": decision,
            "billing_period": payload.get("billing_period"),
            "fet_count": len(records),
            "needs_input": needs,
            "evidence_validation": validation,
            "report": report,
        }

    def verify_output(self, payload, output):
        return output == self.process(payload) and output.get("decision") in {"PASS", "REVIEW", "BLOCK"}


AGENTS = {
    "AVASO_REQUEST_ANALYST": RequestAnalyst,
    "AVASO_FET_RECONCILER": FetReconciler,
    "AVASO_BILLING_CONTROLLER": BillingController,
    "AVASO_BILLING_REPORTER": BillingReporter,
}


def build_registry(keys: Dict[str, bytes] | None = None) -> BlueprintRegistry:
    active_keys = dict(keys or _runtime_keys())
    if set(active_keys) != set(KEY_NAMES):
        raise HiveError("AVASO_KEY_ERROR", "AVASO message key set is invalid")
    registry = BlueprintRegistry()
    registry.register_system_authority(active_keys["HIVE_SYSTEM"])
    for path in sorted((ROOT / "blueprints").glob("*.json")):
        blueprint = _load(path)
        registry.register(
            blueprint,
            AGENTS[blueprint["agent_id"]],
            active_keys[blueprint["agent_id"]],
        )
    return registry


def build_planner(clock=None) -> PromptyPlanner:
    return PromptyPlanner(
        policy=_load(ROOT / "policies" / "planner_policy_v0_1.json"),
        clock=clock,
        hive_registry=build_registry(),
    )


def build_hive(clock=None) -> AxiomHive:
    return AxiomHive(
        registry=build_registry(),
        policy=_load(ROOT / "policies" / "hive_policy_v0_1.json"),
        clock=clock,
    )
