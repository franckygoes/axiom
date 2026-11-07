# AXIOM

AXIOM is a local-first, fail-closed platform for planning and executing bounded agent missions with explicit contracts, deterministic verification, direct governed messaging, and an auditable final decision.

Repository status: **private development repository**

Canonical release branch: `main`

Stable private release: `v1.1.0`

Release source branch: `develop/v1.1.0`

Public license: **not decided**

## Current execution model

```text
Mission Contract + Case File
      |
      v
AXIOM ELITE assessment gate
      |
      v
Prompty Planner -> Prompt Kernel -> Agent Core
      |
      v
Verified Hive Plan
      |
      v
Ruche: governed specialist agents with direct authenticated messages
      |
      v
Governance Kernel: ALLOW / REVIEW / BLOCK
      |
      v
Authenticated Run Journal: interrupt / resume / audit
      |
      v
Mission Control: local operator review and explicit human gates
```

The v0.3 release contains the first governed Specialist Factory:

```text
Mission Contract -> Specialist Candidate -> Validation Report
                 -> Governance Decision -> Frozen Specialist
                 -> per-request governed execution
```

No component receives general autonomy. Unknown contracts, altered bindings, unauthorized routes, missing evidence, or unapproved execution boundaries stop the workflow.

## Run the complete verification

Requirements: Python 3.10 or newer. The platform has no third-party runtime dependency for its verification suite.

```bash
python3 AXIOM_PLATFORM/verify_release.py
```

Current local reference result:

```text
AXIOM_PLATFORM_CHECK=PASS ... tests_total=406
```

Run the end-to-end demonstration:

```bash
python3 AXIOM_PLATFORM/demo.py --check
```

## Repository layout

- `AXIOM_PLATFORM/` — canonical executable platform.
- `AXIOM_PLATFORM/components/governance_kernel/` — final policy decision and historical runtime compatibility.
- `AXIOM_PLATFORM/components/prompt_kernel/` — deterministic Prompt Contract compilation and declared-risk evaluation.
- `AXIOM_PLATFORM/components/elite_agent/` — pre-planning semantic assessment of omissions, contradictions, assumptions, observed risks, confidence, and evidence.
- `AXIOM_PLATFORM/components/mission_registry/` — closed registry for cyber, authorized frozen OSINT, historical market analysis, and synthetic fraud missions.
- `AXIOM_PLATFORM/components/run_journal/` — authenticated persistence, cross-process resume, abrupt recovery, version binding, and anti-replay counts.
- `AXIOM_PLATFORM/components/mission_control/` — loopback-only operator application and explicit human gates.
- `AXIOM_PLATFORM/examples/emblematic_missions/` — four file-backed, SHA-256-bound v0.2 evidence dossiers and sixteen governed scenario proofs.
- `AXIOM_PLATFORM/examples/persistence_recovery/` — cross-process resume, abrupt recovery and anti-replay proof suite.
- `AXIOM_PLATFORM/components/agent_core/` — bounded action, verification, interruption, and audit.
- `AXIOM_PLATFORM/components/prompty_planner/` — structured mission to verified Hive Plan.
- `AXIOM_PLATFORM/components/ruche/` — registered agents and direct governed messages.
- `AXIOM_PLATFORM/components/specialist_factory/` — governed specialist design, freeze, and per-request execution.
- `.agents/skills/` — five private repo-scoped Skills migrated from the historical AXIOM GPTs, with contracts and regression checks.
- `GPT_TO_SKILLS_MIGRATION.md` — migration map, authority boundaries, preserved-source evidence, and deferred UI migration.
- `AXIOM_PLATFORM/docs/ROADMAP_TO_V1.md` — historical v1.0 acceptance roadmap.
- `AXIOM_PLATFORM/docs/BASELINE_AUDIT_V1_0_0.md` — verified v1.0.0 baseline.
- `AXIOM_PLATFORM/docs/ROADMAP_V1_1.md` — v1.1.0 reinforcement gates.
- `AXIOM_PLATFORM/docs/DEVELOPMENT_STATUS_V1_1.md` — compact autonomous-session handoff.
- `AXIOM_PLATFORM/docs/WHITE_PAPER.md` — doctrine, architecture, preuves et limites de la plateforme.
- `AXIOM_PLATFORM/docs/CLAIM_EVIDENCE_MATRIX_V1_1.md` — vingt affirmations bornées par leurs preuves, tests et limites.
- `AXIOM_PLATFORM/docs/OPERATING_GUIDE.md` — mode opératoire de Mission Control.
- `MANUEL_UTILISATION_AXIOM.md` — manuel utilisateur en français avec les exemples cyber, trading/turbo et OSINT.

## Safety and publication boundary

This repository is intended to remain private until the owner explicitly chooses a license and approves public release. No real trading, OSINT collection, publication, purchase, network action, or external side effect is authorized by the current examples.

See [LICENSE_STATUS.md](AXIOM_PLATFORM/LICENSE_STATUS.md), [SECURITY.md](SECURITY.md), and [CONTRIBUTING.md](CONTRIBUTING.md).
