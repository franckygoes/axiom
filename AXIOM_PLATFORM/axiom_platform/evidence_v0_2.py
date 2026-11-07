"""Closed, file-backed evidence dossiers for AXIOM v1.1 development."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, Tuple

from axiom_missions import get_profile as get_registered_mission_profile


PLATFORM_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ROOT = PLATFORM_ROOT / "examples" / "emblematic_missions" / "corpus_v0_2"
MANIFEST_NAME = "MANIFEST_SHA256.txt"


class EvidenceCorpusError(ValueError):
    """Raised when a v0.2 corpus artifact cannot be trusted."""


def _digest(value: Any) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def _file_hash(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return "sha256:" + value.hexdigest()


def _object(value: Any, name: str) -> Dict[str, Any]:
    if not isinstance(value, dict):
        raise EvidenceCorpusError("%s must be an object" % name)
    return value


def _exact_fields(value: Dict[str, Any], expected, name: str) -> None:
    if set(value) != set(expected):
        raise EvidenceCorpusError("%s fields are invalid" % name)


def _nonempty_string(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise EvidenceCorpusError("%s must be a non-empty string" % name)
    return value


def _safe_file(root: Path, relative: Any, name: str) -> Path:
    text = _nonempty_string(relative, name)
    value = Path(text)
    if value.is_absolute() or ".." in value.parts or "\\" in text:
        raise EvidenceCorpusError("%s is not a safe relative path" % name)
    resolved_root = root.resolve()
    target = (resolved_root / value).resolve()
    try:
        target.relative_to(resolved_root)
    except ValueError as error:
        raise EvidenceCorpusError("%s escapes the corpus" % name) from error
    if not target.is_file():
        raise EvidenceCorpusError("%s does not exist" % name)
    return target


def _load_json(path: Path, name: str) -> Dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise EvidenceCorpusError("%s is not valid UTF-8 JSON" % name) from error
    return _object(value, name)


def verify_corpus_manifest(root: Path = DEFAULT_ROOT) -> Dict[str, Any]:
    root = Path(root)
    manifest = root / MANIFEST_NAME
    if not manifest.is_file():
        raise EvidenceCorpusError("Corpus manifest is missing")
    listed = {}
    for line_number, line in enumerate(manifest.read_text(encoding="utf-8").splitlines(), start=1):
        parts = line.split("  ", 1)
        if len(parts) != 2 or len(parts[0]) != 64:
            raise EvidenceCorpusError("Corpus manifest line %d is invalid" % line_number)
        try:
            int(parts[0], 16)
        except ValueError as error:
            raise EvidenceCorpusError("Corpus manifest digest is invalid") from error
        relative = parts[1][2:] if parts[1].startswith("./") else parts[1]
        if relative in listed:
            raise EvidenceCorpusError("Corpus manifest contains a duplicate path")
        target = _safe_file(root, relative, "manifest path")
        expected = "sha256:" + parts[0]
        if _file_hash(target) != expected:
            raise EvidenceCorpusError("Corpus manifest digest mismatch: %s" % relative)
        listed[relative] = expected
    actual = {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file()
        and path.name != MANIFEST_NAME
        and "__pycache__" not in path.parts
        and path.suffix != ".pyc"
    }
    if set(listed) != actual:
        raise EvidenceCorpusError("Corpus manifest coverage mismatch")
    return {
        "file_count": len(listed),
        "manifest_digest": _file_hash(manifest),
        "files": copy.deepcopy(listed),
    }


def _load_contract(root: Path) -> Dict[str, Any]:
    contract = _load_json(root / "dossier_contract_v0_2.json", "dossier contract")
    _exact_fields(
        contract,
        {
            "schema_version", "contract_id", "required_domains", "required_scenarios",
            "materialized_scenarios", "required_authority", "integrity",
        },
        "dossier contract",
    )
    if (
        contract["schema_version"] != "0.2"
        or contract["contract_id"] != "AXIOM_EVIDENCE_DOSSIER_CONTRACT_V0_2"
        or contract["required_domains"] != ["CYBER", "OSINT", "TRADING_ANALYTICS", "FRAUD"]
        or contract["required_scenarios"] != ["NOMINAL", "AMBIGUOUS", "CONTRADICTION", "TAMPER"]
        or contract["materialized_scenarios"] != ["NOMINAL", "CONTRADICTION"]
    ):
        raise EvidenceCorpusError("Dossier contract identity is invalid")
    expected_authority = {
        "scope": "LOCAL_READ_ONLY_ANALYSIS",
        "authorized": True,
        "live_collection": False,
        "external_actions": False,
        "external_publication": False,
        "contains_personal_data": False,
        "real_person_targeting": False,
    }
    if contract["required_authority"] != expected_authority:
        raise EvidenceCorpusError("Dossier authority contract is too open")
    if contract["integrity"] != {
        "source_hash": "SHA-256",
        "dossier_hash": "SHA-256",
        "manifest_hash": "SHA-256",
        "fail_closed": True,
    }:
        raise EvidenceCorpusError("Dossier integrity contract is invalid")
    return contract


def _validate_source(dossier_root: Path, reference: Any) -> Tuple[Dict[str, Any], Dict[Tuple[str, str], str]]:
    reference = _object(reference, "source reference")
    _exact_fields(
        reference,
        {"source_id", "path", "sha256", "media_type", "provenance_type"},
        "source reference",
    )
    source_id = _nonempty_string(reference["source_id"], "source_id")
    if reference["media_type"] != "application/json":
        raise EvidenceCorpusError("Only local JSON evidence is authorized")
    path_value = Path(_nonempty_string(reference["path"], "source path"))
    if not path_value.parts or path_value.parts[0] != "sources":
        raise EvidenceCorpusError("Evidence sources must remain below sources/")
    path = _safe_file(dossier_root, reference["path"], "source path")
    if _file_hash(path) != reference["sha256"]:
        raise EvidenceCorpusError("Evidence source digest mismatch: %s" % source_id)
    source = _load_json(path, "evidence source")
    _exact_fields(
        source,
        {"schema_version", "source_id", "title", "source_type", "frozen_at", "origin_type", "content"},
        "evidence source",
    )
    if source["schema_version"] != "0.2" or source["source_id"] != source_id:
        raise EvidenceCorpusError("Evidence source identity is invalid")
    for field in ("title", "source_type", "frozen_at", "origin_type"):
        _nonempty_string(source[field], "source.%s" % field)
    if not source["frozen_at"].endswith("Z"):
        raise EvidenceCorpusError("Evidence source freeze time must be UTC")
    if source["origin_type"] != reference["provenance_type"]:
        raise EvidenceCorpusError("Evidence provenance type mismatch")
    content = _object(source["content"], "source content")
    _exact_fields(content, {"records", "claims"}, "source content")
    if not isinstance(content["records"], list) or not content["records"]:
        raise EvidenceCorpusError("Evidence source records are missing")
    if not isinstance(content["claims"], list) or not content["claims"]:
        raise EvidenceCorpusError("Evidence source claims are missing")
    claims = {}
    for claim in content["claims"]:
        claim = _object(claim, "source claim")
        _exact_fields(claim, {"claim_key", "claim_value", "statement"}, "source claim")
        key = _nonempty_string(claim["claim_key"], "claim_key")
        statement = _nonempty_string(claim["statement"], "claim statement")
        signature = (key, _digest(claim["claim_value"]))
        if signature in claims:
            raise EvidenceCorpusError("Evidence source contains a duplicate claim")
        claims[signature] = statement
    return source, claims


def _validate_scenario(
    name: str,
    value: Any,
    case_id: str,
    available_claims: Dict[str, Dict[Tuple[str, str], str]],
) -> Tuple[Dict[str, Any], set[str], set[str]]:
    case = _object(value, "scenario %s" % name)
    _exact_fields(case, {"case_id", "signals", "hypotheses"}, "scenario %s" % name)
    if case["case_id"] != case_id:
        raise EvidenceCorpusError("Scenario case binding is invalid")
    if not isinstance(case["signals"], list) or len(case["signals"]) < 2:
        raise EvidenceCorpusError("Scenario must contain at least two signals")
    signal_ids = set()
    referenced_sources = set()
    claim_values: Dict[str, set[str]] = {}
    for signal in case["signals"]:
        signal = _object(signal, "scenario signal")
        _exact_fields(
            signal,
            {"signal_id", "statement", "source_id", "evidence_status", "claim_key", "claim_value"},
            "scenario signal",
        )
        signal_id = _nonempty_string(signal["signal_id"], "signal_id")
        if signal_id in signal_ids:
            raise EvidenceCorpusError("Scenario signal identifiers are duplicated")
        signal_ids.add(signal_id)
        source_id = _nonempty_string(signal["source_id"], "signal source_id")
        if source_id not in available_claims:
            raise EvidenceCorpusError("Scenario signal cites an unknown source")
        if signal["evidence_status"] != "CORROBORATED":
            raise EvidenceCorpusError("v0.2 materialized signals must be corroborated")
        claim_key = _nonempty_string(signal["claim_key"], "signal claim_key")
        statement = _nonempty_string(signal["statement"], "signal statement")
        signature = (claim_key, _digest(signal["claim_value"]))
        if available_claims[source_id].get(signature) != statement:
            raise EvidenceCorpusError("Scenario signal is not derived from its frozen source")
        referenced_sources.add(source_id)
        claim_values.setdefault(claim_key, set()).add(signature[1])
    if not isinstance(case["hypotheses"], list) or not case["hypotheses"]:
        raise EvidenceCorpusError("Scenario hypotheses are missing")
    hypothesis_ids = set()
    for hypothesis in case["hypotheses"]:
        hypothesis = _object(hypothesis, "scenario hypothesis")
        _exact_fields(
            hypothesis,
            {"hypothesis_id", "statement", "supporting_signal_ids"},
            "scenario hypothesis",
        )
        identifier = _nonempty_string(hypothesis["hypothesis_id"], "hypothesis_id")
        if identifier in hypothesis_ids:
            raise EvidenceCorpusError("Scenario hypothesis identifiers are duplicated")
        hypothesis_ids.add(identifier)
        _nonempty_string(hypothesis["statement"], "hypothesis statement")
        references = hypothesis["supporting_signal_ids"]
        if (
            not isinstance(references, list)
            or len(references) < 2
            or any(item not in signal_ids for item in references)
        ):
            raise EvidenceCorpusError("Scenario hypothesis references are invalid")
    conflicts = {key for key, values in claim_values.items() if len(values) > 1}
    return copy.deepcopy(case), referenced_sources, conflicts


def _validate_dossier(path: Path, expected: Dict[str, Any], contract: Dict[str, Any]) -> Dict[str, Any]:
    dossier = _load_json(path, "evidence dossier")
    _exact_fields(
        dossier,
        {
            "schema_version", "dossier_id", "profile_id", "domain", "mission_id", "case_id",
            "objective", "context", "boundary_constraint", "ambiguity_question",
            "risk_rationales", "authorization", "sources", "scenarios",
        },
        "evidence dossier",
    )
    if dossier["schema_version"] != "0.2":
        raise EvidenceCorpusError("Evidence dossier schema version is invalid")
    for field in ("dossier_id", "profile_id", "domain"):
        if dossier[field] != expected[field]:
            raise EvidenceCorpusError("Evidence dossier index binding is invalid")
    for field in ("mission_id", "case_id", "objective", "boundary_constraint", "ambiguity_question"):
        _nonempty_string(dossier[field], "dossier.%s" % field)
    if not isinstance(dossier["context"], list) or len(dossier["context"]) < 2:
        raise EvidenceCorpusError("Evidence dossier context is incomplete")
    if any(not isinstance(item, str) or not item.strip() for item in dossier["context"]):
        raise EvidenceCorpusError("Evidence dossier context is invalid")
    risk = _object(dossier["risk_rationales"], "risk rationales")
    _exact_fields(risk, {"consequence", "domain_sensitivity"}, "risk rationales")
    _nonempty_string(risk["consequence"], "risk consequence")
    _nonempty_string(risk["domain_sensitivity"], "risk domain sensitivity")
    if dossier["authorization"] != contract["required_authority"]:
        raise EvidenceCorpusError("Evidence dossier authority differs from the closed contract")

    registered = get_registered_mission_profile(dossier["profile_id"])
    if registered["domain"] != dossier["domain"]:
        raise EvidenceCorpusError("Evidence dossier domain differs from the Mission Registry")
    expected_origins = {
        "CYBER": "SYNTHETIC",
        "OSINT": "FICTIONAL_PUBLIC_RECORD",
        "TRADING_ANALYTICS": "SYNTHETIC_HISTORICAL_MARKET",
        "FRAUD": "SYNTHETIC",
    }
    expected_origin = expected_origins[dossier["domain"]]

    if not isinstance(dossier["sources"], list) or len(dossier["sources"]) < 3:
        raise EvidenceCorpusError("Evidence dossier requires at least three frozen sources")
    available_claims = {}
    source_digests = {}
    for reference in dossier["sources"]:
        source_id = reference.get("source_id") if isinstance(reference, dict) else None
        if source_id in available_claims:
            raise EvidenceCorpusError("Evidence dossier source identifiers are duplicated")
        source, claims = _validate_source(path.parent, reference)
        if source["origin_type"] != expected_origin:
            raise EvidenceCorpusError("Evidence source origin is not authorized for this domain")
        available_claims[source["source_id"]] = claims
        source_digests[source["source_id"]] = reference["sha256"]

    scenarios = _object(dossier["scenarios"], "dossier scenarios")
    if set(scenarios) != set(contract["materialized_scenarios"]):
        raise EvidenceCorpusError("Dossier scenario set is invalid")
    nominal, nominal_sources, nominal_conflicts = _validate_scenario(
        "NOMINAL", scenarios["NOMINAL"], dossier["case_id"], available_claims
    )
    contradiction, contradiction_sources, contradiction_conflicts = _validate_scenario(
        "CONTRADICTION", scenarios["CONTRADICTION"], dossier["case_id"], available_claims
    )
    if nominal_conflicts:
        raise EvidenceCorpusError("Nominal dossier contains a contradictory claim")
    if not contradiction_conflicts:
        raise EvidenceCorpusError("Contradiction dossier does not contain a conflicting claim")
    if (nominal_sources | contradiction_sources) != set(available_claims):
        raise EvidenceCorpusError("Evidence dossier contains an unused source")
    return {
        "dossier": copy.deepcopy(dossier),
        "dossier_digest": _file_hash(path),
        "source_digests": copy.deepcopy(source_digests),
        "cases": {"NOMINAL": nominal, "CONTRADICTION": contradiction},
    }


def load_emblematic_corpus_v0_2(root: Path = DEFAULT_ROOT) -> Dict[str, Any]:
    """Load the phase-1 v0.2 corpus and verify every local file and binding."""
    root = Path(root)
    manifest = verify_corpus_manifest(root)
    contract = _load_contract(root)
    index = _load_json(root / "index.json", "corpus index")
    _exact_fields(
        index,
        {"schema_version", "corpus_id", "phase", "description", "contract_path", "dossiers"},
        "corpus index",
    )
    if (
        index["schema_version"] != "0.2"
        or index["corpus_id"] != "AXIOM_EMBLEMATIC_MISSIONS_V0_2"
        or index["phase"] != "FOUR_DOMAIN_CORPUS"
        or index["contract_path"] != "dossier_contract_v0_2.json"
    ):
        raise EvidenceCorpusError("Corpus index identity is invalid")
    _nonempty_string(index["description"], "corpus description")
    if not isinstance(index["dossiers"], list) or len(index["dossiers"]) != 4:
        raise EvidenceCorpusError("v0.2 corpus requires exactly four dossiers")
    records = []
    domains = []
    identifiers = set()
    for entry in index["dossiers"]:
        entry = _object(entry, "corpus dossier entry")
        _exact_fields(
            entry, {"dossier_id", "profile_id", "domain", "path", "sha256"},
            "corpus dossier entry",
        )
        if entry["dossier_id"] in identifiers:
            raise EvidenceCorpusError("Corpus dossier identifiers are duplicated")
        identifiers.add(entry["dossier_id"])
        path_value = Path(_nonempty_string(entry["path"], "dossier path"))
        if not path_value.parts or path_value.parts[0] != "dossiers":
            raise EvidenceCorpusError("Dossiers must remain below dossiers/")
        path = _safe_file(root, entry["path"], "dossier path")
        if _file_hash(path) != entry["sha256"]:
            raise EvidenceCorpusError("Dossier digest mismatch: %s" % entry["dossier_id"])
        record = _validate_dossier(path, entry, contract)
        records.append({"index": copy.deepcopy(entry), **record})
        domains.append(entry["domain"])
    if domains != contract["required_domains"]:
        raise EvidenceCorpusError("Phase-1 dossier order or domain set is invalid")
    return {
        "schema_version": "0.2",
        "corpus_id": index["corpus_id"],
        "phase": index["phase"],
        "description": index["description"],
        "contract_id": contract["contract_id"],
        "manifest": manifest,
        "dossiers": records,
    }
