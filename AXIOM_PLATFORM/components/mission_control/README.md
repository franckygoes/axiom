# AXIOM Mission Control v0.1.0

Mission Control is the local operator application for the governed AXIOM runtime. It binds only to `127.0.0.1` and uses no external asset, service or runtime dependency.

The workflow is intentionally staged:

1. import or edit a Mission Contract and Case File;
2. inspect AXIOM ELITE and the Prompty Hive Plan;
3. provide a real reviewer identifier and rationale;
4. execute the registered Ruche, then inspect its messages and decision;
5. explicitly resume into final Governance Kernel evaluation;
6. inspect the authenticated persistent artifacts.

Mission Control never invents a reviewer, auto-approves a gate, deletes a run, publishes a result or binds to a non-loopback address.

Start locally:

```bash
PYTHONPATH=AXIOM_PLATFORM/components/mission_control python3 -m axiom_mission_control --storage ./axiom-local-runs
```
