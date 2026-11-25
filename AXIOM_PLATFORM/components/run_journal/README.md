# AXIOM Run Journal v0.4.0

Run Journal persists one governed mission as authenticated local JSON:

- exact mission and case bindings;
- planner, Ruche and final governance artifacts;
- an append-only HMAC-SHA256 audit chain;
- an authenticated artifact manifest;
- current stage, interruption status and component versions.
- an optional human approval bound to the exact plan, reviewer identifier and rationale.
- optional natural-language intake artifacts bound to the exact executed mission,
  case, model profile, request digest and normalization digest.

A resume operation requires the same local authentication key and the exact platform/component versions. Altered state, artifacts, audit events, intake bindings, manifests, unexpected files, invalid transitions and version drift fail closed.

Verification also reports authenticated event-type counts. AXIOM uses those
counts and immutable planner/Hive artifact digests to prove that a completed
stage was not executed twice. Abrupt recovery is accepted only from an active,
fully verified checkpoint, after explicit termination confirmation, and must
bind the exact stage and audit-chain tip.

The authentication key is supplied by the local operator at runtime and is never written into the journal.
