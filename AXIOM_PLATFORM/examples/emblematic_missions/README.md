# AXIOM Emblematic Missions v0.1

This directory contains four concrete, local and deliberately bounded AXIOM demonstrations:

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

Run `python3 build_proofs.py` from this directory to regenerate the deterministic proof bundle and its SHA-256 manifest.
