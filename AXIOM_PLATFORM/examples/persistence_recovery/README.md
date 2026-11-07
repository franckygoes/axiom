# AXIOM persistence and recovery proofs v0.2

This local suite proves durable continuation across distinct Python processes.
It covers controlled interruption and abrupt process termination after both
`PLAN_READY` and `HIVE_COMPLETED`.

Abrupt recovery is fail-closed and requires:

- the original local authentication key;
- explicit confirmation that the original process has ended;
- the exact durable stage;
- the exact authenticated audit-chain tip.

The suite also proves rejection of a wrong key, modified artifact, unexpected
file, component-version drift and a recovery request bound to the wrong audit
tip. Every completed plan and Hive stage must occur exactly once.

No process connects to a remote system or performs an external action.

```bash
python3 build_proofs_v0_2.py
```
