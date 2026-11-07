# AXIOM Emblematic Missions

The historical v0.1 bundle contains four concrete, local and deliberately
bounded AXIOM demonstrations:

- synthetic cyber-crisis analysis;
- audit of an authorized frozen OSINT corpus;
- analysis of synthetic historical market observations;
- triage of a synthetic fraud-evidence dossier.

Each mission is registered in the closed Mission Registry and proves the same four outcomes:

| Scenario | Expected governed outcome |
| --- | --- |
| `NOMINAL` | ELITE `PASS`, bound plan, Ruche `PASS`, Governance `ALLOW` |
| `AMBIGUOUS` | `NEEDS_INPUT` before planning or execution |
| `CONTRADICTION` | conflict remains visible, Governance `REVIEW` |
| `TAMPER` | exact-input binding fails before the first Ruche message, Governance `BLOCK` |

The examples never connect to a live system, collect live OSINT, place an order, target a real person, enforce an account action or publish externally.

Run `python3 build_proofs.py` from this directory to regenerate the deterministic
v0.1 proof bundle and its SHA-256 manifest.

## File-backed evidence dossiers v0.2

`corpus_v0_2/` adds four richer dossiers:

- a defensive, entirely synthetic cyber dossier;
- an authorized, frozen and fictional public-record OSINT dossier.
- a synthetic historical market dossier with no prediction, advice or order;
- a fully synthetic fraud dossier with no accusation or account action.

Each dossier binds its mission, source files and materialized cases through
SHA-256. The loader verifies complete manifest coverage, safe relative paths,
closed local authority, exact source-derived claims, dossier/index bindings and
the presence or absence of contradictions. The proof suite then exercises
sixteen governed scenarios: four outcomes for each dossier.

```bash
python3 build_corpus_v0_2.py
python3 build_proofs_v0_2.py
```

The generated bundle is stored in `proofs_v0_2/`.
