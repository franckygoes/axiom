# Run Journal architecture

The journal advances through a fixed stage graph:

`MISSION_ACCEPTED -> PLAN_READY -> HIVE_COMPLETED -> GOVERNANCE_COMPLETED`

Prompty may instead end at `PLANNER_STOPPED`. Non-terminal stages may be marked `INTERRUPTED` and later returned to `ACTIVE`; resumption never skips a stage.

`state.json`, `artifact_manifest.json`, `audit_chain.json` and every event are authenticated with HMAC-SHA256. Artifact bytes are bound by SHA-256, while mission and case JSON values are also bound canonically. The key remains outside the persisted directory.
