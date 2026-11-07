# AXIOM Mission Control v0.2.0

Mission Control is the local operator application for the governed AXIOM runtime. It binds only to `127.0.0.1` and uses no external asset, service or runtime dependency.

The workflow is intentionally staged:

1. import or edit a Mission Contract and Case File;
2. inspect AXIOM ELITE and the Prompty Hive Plan;
3. provide a real reviewer identifier and rationale;
4. inspect the mission dossier, source identifiers, artifact hashes and authenticated gate timeline;
5. execute the registered Ruche, then inspect its shaped agents, direct messages and decision;
6. explicitly resume into final Governance Kernel evaluation;
7. verify the anti-replay attestation and export a self-contained local proof bundle.

An active checkpoint left by an abruptly terminated process can be adopted only
after explicit termination confirmation and an exact stage/event-tip match. The
adoption records the interruption but never crosses the next human gate.

Mission Control never invents a reviewer, auto-approves a gate, silently replays
an agent, deletes a run, publishes a result or binds to a non-loopback address.

Start locally:

```bash
PYTHONPATH=AXIOM_PLATFORM/components/mission_control python3 -m axiom_mission_control --storage ./axiom-local-runs
```
