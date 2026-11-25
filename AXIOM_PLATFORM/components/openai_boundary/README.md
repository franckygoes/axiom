# AXIOM OpenAI Boundary 0.1.0

This component defines the fail-closed boundary for a future OpenAI provider
adapter. It creates versioned request contracts and verifies synthetic provider
observations without making network calls.

Version 0.1.0 deliberately has no API key handling, SDK dependency, remote
tool, MCP, background execution or external action. A verified observation is
still only candidate evidence. It never produces AXIOM `ALLOW`.

```bash
PYTHONDONTWRITEBYTECODE=1 python3 verify_release.py
```
