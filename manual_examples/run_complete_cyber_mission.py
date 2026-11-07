#!/usr/bin/env python3
"""Run the complete governed AXIOM cyber example from question to proof export."""

from __future__ import annotations

import argparse
import json
import os
import secrets
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MISSION_CONTROL = ROOT / "AXIOM_PLATFORM" / "components" / "mission_control"
if str(MISSION_CONTROL) not in sys.path:
    sys.path.insert(0, str(MISSION_CONTROL))

from axiom_mission_control import MissionControlService  # noqa: E402


QUESTION = (
    "À partir du dossier cyber fictif fourni, produis un briefing défensif "
    "sourcé. Sépare les faits corroborés, les éléments non vérifiés et les "
    "contradictions. N'attribue pas l'incident à un acteur sans preuve et "
    "n'effectue aucune action externe."
)


def load_or_create_key(path: Path) -> bytes:
    target = path.expanduser().resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        key = target.read_bytes()
    else:
        key = secrets.token_bytes(32)
        descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(key)
    if len(key) < 16:
        raise SystemExit("La clé du journal doit contenir au moins 16 octets.")
    return key


def require_confirmation(expected: str, prompt: str, already_confirmed: bool) -> None:
    if already_confirmed:
        return
    if input(prompt).strip() != expected:
        raise SystemExit("Arrêt demandé par l'opérateur. La mission reste au dernier checkpoint.")


def print_plan(run: dict) -> None:
    print("\nÉTAPE 1 — PLAN PRÉPARÉ")
    print("run_id=%s" % run["run_id"])
    print("status=%s" % run["status"])
    print("stage=%s" % run["stage"])
    print("elite=%s" % run["planner"]["elite_status"])
    print("planner=%s" % run["planner"]["status"])
    print("plan_id=%s" % run["planner"]["plan_id"])
    print("agents=%s" % " -> ".join(run["planner"]["agents"]))
    print("integrity=%s" % run["integrity"])


def print_hive(run: dict) -> None:
    print("\nÉTAPE 2 — RUCHE TERMINÉE, GOUVERNANCE EN ATTENTE")
    print("status=%s" % run["status"])
    print("stage=%s" % run["stage"])
    print("hive_status=%s" % run["hive"]["status"])
    print("hive_decision=%s" % run["hive"]["decision"])
    print("messages=%s" % run["hive"]["message_count"])
    print("message_chain_verified=%s" % run["hive"]["message_chain_verified"])
    print("agents_audited=%s" % len(run["agents"]))


def print_final(run: dict, export_path: Path) -> None:
    print("\nÉTAPE 3 — RÉSULTAT GOUVERNÉ ET PERSISTÉ")
    print("status=%s" % run["status"])
    print("stage=%s" % run["stage"])
    print("platform_status=%s" % run["final"]["platform_status"])
    print("governance_decision=%s" % run["final"]["governance_decision"])
    print("hive_plan_bound=%s" % run["final"]["hive_plan_bound"])
    print("plan_event_count=%s" % run["anti_replay"]["plan_event_count"])
    print("hive_event_count=%s" % run["anti_replay"]["hive_event_count"])
    print("no_completed_stage_reexecution=%s" % run["anti_replay"]["no_completed_stage_reexecution"])
    print("proof_bundle=%s" % export_path)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Exemple AXIOM complet : question, Ruche, gouvernance et preuve"
    )
    parser.add_argument("--storage", type=Path, required=True)
    parser.add_argument(
        "--key-file",
        type=Path,
        default=Path("~/.axiom/manual-cyber-example.key"),
    )
    parser.add_argument("--reviewer")
    parser.add_argument("--reason")
    parser.add_argument("--approve-plan", action="store_true")
    parser.add_argument("--submit-governance", action="store_true")
    args = parser.parse_args()

    service = MissionControlService(
        args.storage,
        load_or_create_key(args.key_file),
    )
    example = service.example()

    print("QUESTION UTILISATEUR")
    print(QUESTION)
    planned = service.start(example["mission"], example["case_file"])
    print_plan(planned)

    require_confirmation(
        "APPROUVER",
        "\nTapez APPROUVER pour autoriser ce plan exact : ",
        args.approve_plan,
    )
    reviewer = args.reviewer or input("Identifiant du réviseur : ").strip()
    reason = args.reason or input("Motif lié au plan exact : ").strip()
    after_hive = service.approve(planned["run_id"], reviewer, reason)
    print_hive(after_hive)

    require_confirmation(
        "GOUVERNER",
        "\nTapez GOUVERNER pour soumettre le résultat à la gouvernance : ",
        args.submit_governance,
    )
    final = service.resume(planned["run_id"])
    bundle = service.export_proof_bundle(planned["run_id"])
    export_path = args.storage.resolve() / (planned["run_id"] + "-proof-bundle.json")
    export_path.write_text(
        json.dumps(bundle, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    export_path.chmod(0o600)
    print_final(final, export_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
