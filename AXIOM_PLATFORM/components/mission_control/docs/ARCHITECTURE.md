# Mission Control architecture

The browser receives static HTML, CSS and JavaScript from a Python standard-library HTTP server bound to `127.0.0.1`. Mutating requests require a random in-memory session token. Host validation, a one-megabyte request budget, strict JSON routes, CSP and path allow-lists fail closed.

The service calls the canonical persistent runtime; it does not reproduce planning, agents or governance. Run Journal authenticates every durable state. Human approval is bound to the exact Hive Plan and records the supplied reviewer identity and rationale.

The development candidate adds a generic natural-language intake boundary. A
dedicated model must normalize the request into the existing structured runtime
contracts. The raw request, normalized result, Mission Contract and Case File
are digest-bound in Run Journal. Only `AVASO_BILLING_V0_1` is exposed; it uses a
dedicated planner policy, registry, Blueprints and Ruche. Unknown or incomplete
intent fails closed before runtime execution.
