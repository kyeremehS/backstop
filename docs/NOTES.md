# NOTES

## 2026-12-03 — Versioning convention (human decision)

Each phase milestone gets a version bump in `pyproject.toml` +
`src/backstop/__init__.py`, plus a git tag. Scheme: `0.0.x` during skeleton
phases, `0.1.x` while the agent core is under construction, `0.2.x`+ for
eval-refinement phases. Rationale: RunReports should record the package
version so any eval result traces to an exact code state. Phase 0 = `0.1.0`.

## 2026-12-03 — Phase 0 done; machine quirks; name check

- Phase 0 complete: `uv` project builds, `backstop --help` and
  `backstop version` run, ruff/mypy(strict)/pytest all clean.
- **Name availability:** `backstop` is already on PyPI (someone's v0.1.1);
  `backstopjs/backstopjs` is the well-known BackstopJS on GitHub. The
  `backstop/backstop` org is free. Publishing to PyPI is out of scope for v1
  (SPEC section 2), so the working name stays `backstop`. Decision for the
  human: rename (e.g. `backstop-agent`) only if/when publishing.
- **Windows App Control policy** on this machine blocks spawning
  `.venv\Scripts\mypy.exe` and `pytest.exe` (os error 4551). Workaround that
  works: `uv run python -m pytest` and `uv run python -m mypy`.
  `uv run ruff` is fine. Use the module form in CI/docs on this machine.
- Typer collapses a single-command app into the app itself; a callback was
  added to `cli.py` to keep subcommand mode.

## 2026-12-03 — LLM provider chosen: OpenRouter

The user has an OpenRouter API key; that is the provider for `model.py`.

Decisions:
- Use the `openai` Python SDK with `base_url = "https://openrouter.ai/api/v1"`.
  OpenRouter is OpenAI-compatible, so native tool calling works through the
  standard `tools` parameter. This satisfies SPEC's "one provider SDK behind a
  single function" without writing custom HTTP handling.
- API key comes from the `OPENROUTER_API_KEY` environment variable. No secrets
  in the repo (AGENTS.md rule).
- Model ids are OpenRouter-style `vendor/model` strings (e.g.
  `anthropic/claude-sonnet-4.5`); provider and model name stay config-driven
  per SPEC section 3.

Deferred to Phase 4: adding the `openai` dependency to `pyproject.toml`
(comment updated already), writing `model.py`, choosing the default model id
for evals (cost/performance comparison is Phase 10).
