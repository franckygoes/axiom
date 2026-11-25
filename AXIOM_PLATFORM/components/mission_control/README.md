# AXIOM Mission Control v0.3.0 — candidat local

Ce répertoire de travail étend la base gelée v0.2 avec une entrée en langage
naturel et un premier modèle dédié `AVASO_BILLING_V0_1`. Il ne constitue pas
une nouvelle release et n'est ni publié ni partagé.

Mission Control is the local operator application for the governed AXIOM runtime. It binds only to `127.0.0.1` and uses no external asset, service or runtime dependency.

The workflow is intentionally staged:

1. describe a mission in natural language and select an explicitly registered dedicated model;
2. inspect the normalized Mission Contract and Case File before runtime transmission;
3. inspect AXIOM ELITE and the Prompty Hive Plan;
4. provide a real reviewer identifier and rationale;
5. inspect the mission dossier, source identifiers, artifact hashes and authenticated gate timeline;
6. execute the registered Ruche, then inspect its shaped agents, direct messages and decision;
7. explicitly resume into final Governance Kernel evaluation;
8. verify the anti-replay attestation and export a self-contained local proof bundle.

The natural-language route is fail-closed. It never selects another domain by
analogy. The first and only exposed model is AVASO Billing, with its own policy,
Blueprints and agents. Missing period, FET or pricing evidence remains
`NEEDS_INPUT` or `REVIEW`.

An AVASO `PASS` is accepted only when the evidence report proves corroborated
FET identity, exact period binding, positive amount and rate, an identified rate
source, and verified pricing.

An active checkpoint left by an abruptly terminated process can be adopted only
after explicit termination confirmation and an exact stage/event-tip match. The
adoption records the interruption but never crosses the next human gate.

Mission Control never invents a reviewer, auto-approves a gate, silently replays
an agent, deletes a run, publishes a result or binds to a non-loopback address.

Start locally:

```bash
PYTHONPATH=AXIOM_PLATFORM/components/mission_control python3 -m axiom_mission_control --storage ./axiom-local-runs
```
