# Backstop

An AI on-call agent for the OpenTelemetry Demo shop. When something breaks,
Backstop detects the incident, investigates with read-only tools, proposes a
safe fix, waits for human approval, applies it, and verifies it worked.

The real deliverable is the eval harness: scored scenarios, failure taxonomy,
and red-team findings. See `docs/SPEC.md` and `docs/PLAN.md`.

## Status

Phase 0 (skeleton). Not yet functional.

## Development

```sh
uv sync
uv run pytest
uv run ruff check .
uv run pyright
```

(Type checker is pyright — mypy's native modules are blocked by Smart App
Control on the dev machine. See `docs/NOTES.md`.)
