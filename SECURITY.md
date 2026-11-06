# Security policy

AXIOM is under private development and is not a production authorization system.

## Reporting a vulnerability

Do not publish suspected vulnerabilities. Report them privately to the repository owner with:

- the affected component and version;
- a minimal reproducible case;
- the expected and observed fail-closed behavior;
- whether integrity, authorization, audit, or information exposure is affected.

## Current security boundary

- No external action, network call, publication, purchase, or real trade is authorized.
- Demo authentication material is local test material and must never be reused in production.
- A successful agent execution is not an authorization decision.
- Every released example must use synthetic, public, or explicitly authorized data.
- Public release is forbidden until a license and a dedicated disclosure policy are approved.

The complete v1 threat model, trust boundaries, covered threats, and explicit
non-goals are documented in `AXIOM_PLATFORM/docs/SECURITY_MODEL.md`.
