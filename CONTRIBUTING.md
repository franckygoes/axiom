# Contributing

AXIOM is currently a private owner-controlled project. External contributions are not accepted until the publication and licensing policy is decided.

## Engineering rules

1. Preserve fail-closed behavior.
2. Do not add implicit agents, routes, permissions, or external actions.
3. Bind every execution to versioned contracts and exact evidence digests.
4. Add negative and tampering tests for every new authorization boundary.
5. Rebuild the relevant SHA-256 manifests after an intentional file change.
6. Run `python3 AXIOM_PLATFORM/verify_release.py` before committing.
7. Keep historical sources out of the canonical Git repository.

Development occurs on scoped branches. `main` contains only verified baselines.
