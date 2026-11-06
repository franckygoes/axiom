# AXIOM Run Journal v0.2.0

Run Journal persists one governed mission as authenticated local JSON:

- exact mission and case bindings;
- planner, Ruche and final governance artifacts;
- an append-only HMAC-SHA256 audit chain;
- an authenticated artifact manifest;
- current stage, interruption status and component versions.
- an optional human approval bound to the exact plan, reviewer identifier and rationale.

A resume operation requires the same local authentication key and the exact platform/component versions. Altered state, artifacts, audit events, manifests, unexpected files, invalid transitions and version drift fail closed.

The authentication key is supplied by the local operator at runtime and is never written into the journal.
