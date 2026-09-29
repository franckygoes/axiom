# AXIOM v0.3.0 — Architecture review checkpoint

Date: 29 septembre 2026
Branch: `develop/v0.3.0`
Scope: local experimental proof, no publication or external integration

## Decision

The v0.3.0 proof architecture is coherent for the synthetic document-coherence
domain. The path from Mission Contract to bounded execution is reproducible,
digest-bound, governed and covered by fail-closed tests.

The architecture is approved only for continued local experimentation.
It is not approved for production data or MVDG integration.

## Authority boundary

The frozen specialist has no general execution authority. It carries one
registered operation and requires a Governance Kernel decision for every
request. Network access, external actions, dynamic capability creation,
governance modification and publication remain forbidden.

## Input integrity decision

Input names are insufficient as an authorization boundary. Each authorized
input is therefore recorded in the Mission Contract with its canonical SHA-256
digest. The frozen specialist inherits these bindings. Execution verifies both
the supplied corpus and its expected-document register against the frozen
digests, including when a caller rebuilds a request after altering content.
A local authorized-specialist registry pins the exact frozen package digest,
preventing a rewritten and re-hashed package from becoming trusted by itself.

## Evidence and audit

Each completed request produces an EvidenceBundle, an ExecutionResult and a
separate hash-chained audit trail. The checked-in synthetic proof exercises
PASS, REVIEW and BLOCK. Malformed nested corpus records, stale request digests,
re-hashed altered corpora, unauthorized operations and modified specialist
packages fail closed.

A second Governance Kernel decision controls result disposition after analysis.
Only PASS becomes ACCEPTED. REVIEW remains HUMAN_REVIEW_REQUIRED and BLOCK
becomes REJECTED; technical completion alone never grants operational acceptance.
REVIEW also emits a digest-bound HumanReviewRequest. It records only a pending
request and never fabricates a reviewer identity or a human decision.
The request uses a closed schema and a bidirectional binding with the execution
result; adding fields or re-hashing an altered request does not make it valid.

## Residual limits

- one specialist profile and one bounded operation;
- synthetic corpus only;
- deterministic local rules rather than general semantic evaluation;
- no production identity, signing infrastructure or external connectors;
- the local registry is an experimental trust anchor, not production signing;
- no persistent expert memory or Mission Control;
- no MVDG data and no claim of MVDG equivalence.

A separate governance decision is required before introducing any real corpus,
external capability or production identity mechanism.
