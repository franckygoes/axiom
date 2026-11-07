# Run Journal architecture

The journal advances through a fixed stage graph:

`MISSION_ACCEPTED -> PLAN_READY -> HIVE_COMPLETED -> GOVERNANCE_COMPLETED`

Prompty may instead end at `PLANNER_STOPPED`. Non-terminal stages may be marked `INTERRUPTED` and later returned to `ACTIVE`; resumption never skips a stage.

An abruptly terminated process may leave a fully committed checkpoint marked
`ACTIVE`. Recovery first verifies the complete journal, then requires an exact
stage, event-tip binding and explicit confirmation that the former process has
ended before recording authenticated `RUN_INTERRUPTED` and `RUN_RESUMED`
events. Partial or inconsistent checkpoints fail closed.

`state.json`, `artifact_manifest.json`, `audit_chain.json` and every event are authenticated with HMAC-SHA256. Artifact bytes are bound by SHA-256, while mission and case JSON values are also bound canonically. The key remains outside the persisted directory.
