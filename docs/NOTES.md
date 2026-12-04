# NOTES

## 2026-12-04 — Jaeger UI: stable URL

- Jaeger UI lives at **http://localhost:16686/jaeger/ui/** (the demo's Jaeger
  v2 sets `base_path: /jaeger/ui`; hitting the root `/` 404s).
- The upstream demo maps Jaeger ports single-value (`"${JAEGER_UI_PORT}"`),
  which makes Docker assign a random host port on every recreate. Fixed with
  a local `compose.override.yaml` in `Desktop/opentelemetry-demo` pinning
  `16686:16686` (and `4317:4317`). Note: with explicit `-f` compose files,
  the override must be passed explicitly too:
  `docker compose -f compose.yaml -f compose.observability.yaml -f compose.override.yaml ...`

## 2026-12-04 — Storefront "one screen" bug: root cause = empty database

Symptom: storefront showed only the banner/header; no products, no links,
empty currency switcher; /api/products took 5–15s and 504'd.

Diagnosis chain (worth remembering — all verified with our own telemetry):
1. Prometheus spanmetrics showed `product-catalog ListProducts` averaging
   ~30s — the bottleneck, not the frontend.
2. product-catalog's DB (`astronomy-db` Postgres) had **zero tables**: the
   `catalog` schema didn't exist. product-catalog retried/scanned an empty
   DB → seconds-long spans → frontend's ~2s gRPC deadline blown → empty SSR.
3. Why empty: the postgres datadir initialized during the earlier
   thrashing/healthcheck-failing boot, and `/docker-entrypoint-initdb.d/init.sql`
   only runs on first init of a fresh datadir — seeding never happened.

Fix: `docker compose up -d --force-recreate --renew-anon-volumes astronomy-db`
(seed ran on boot: `catalog.products` now has 10 rows), then
`docker restart product-catalog frontend`. Result: /api/products in ~50ms.

Other findings:
- The Postgres healthcheck (`pg_isready`, no user) spams
  `FATAL: role "root" does not exist` every 5s — harmless noise.
- New demo frontend (Next 15, TURBOPACK): product route is
  `/product/{id}` (singular); the old `/products/{id}` is 404.
- Home SSR shell does not include the product grid; products render
  client-side after hydration — curl-based checks will not see them.
- We run `latest` demo images (newer than IMAGE_VERSION=3.1.0 in .env);
  mixed pinning hasn't hurt yet, but if services misbehave together, pin
  `DEMO_VERSION=3.1.0` in `.env.override` and recreate everything.

## 2026-12-03 — Phase 1: environment healthy (post memory bump)

- Fixed via `%USERPROFILE%\.wslconfig` (`[wsl2] memory=8GB swap=2GB`) +
  `wsl --shutdown`. Docker Desktop's resource slider was hidden/inert; the
  file works regardless.
- After the bump: all services healthy, storefront stable, no more embedded
  DNS timeouts. Heavy extras (opensearch, grafana, telemetry-docs, flagd-ui,
  opamp-server) were stopped anyway — opensearch alone was 50% CPU + 1GB,
  and Backstop needs only Jaeger + Prometheus. Restart them with
  `docker start <name>` if wanted.
- **Working endpoints:**
  - Storefront: http://localhost:8080 (via frontend-proxy; ~2-13s page times
    under generated load — acceptable for manual work)
  - Jaeger UI: http://localhost:<host-port>/jaeger/ui — the host port is
    **ephemeral** (something else claims 16686 on this machine); find it with
    `docker port jaeger 16686`. UI works; JSON API is v2-style:
    `GET /jaeger/ui/api/v3/services` returns 200 with all services.
  - Prometheus: http://localhost:9090 (/-/healthy 200)
- WSL `--shutdown` left Docker Desktop in a stale state (broken port
  forwards, `docker exec` overlayfs errors). Recreate affected containers
  (`docker compose up -d --force-recreate jaeger prometheus flagd`) after any
  WSL shutdown.
- otel-collector "kafkametrics lookup kafka no such host" errors are expected
  (kafka only exists with compose.full.yaml) — ignore.
- Jaeger v2 read API: classic `/api/*` paths 404 with this config; use
  `/jaeger/ui/api/v3/*` (or the gRPC 16685 port). Relevant for Phase 7 trace
  analysis.

## 2026-12-03 — Phase 1 in progress: shop environment findings

- OTel Demo cloned to a sibling folder `Desktop/opentelemetry-demo` (shallow,
  outside the backstop repo). New repo layout: `compose.yaml` (+ optional
  `compose.full.yaml` / `compose.observability.yaml`), not `docker-compose.yml`.
- Stack started: **core + observability minus extras**. Stopped opensearch,
  grafana, opamp-server, flagd-ui, telemetry-docs to fit the VM's small memory
  allocation. Backstop only needs Jaeger (32MB) + Prometheus (99MB); those
  stay. Fault injection will edit flagd's mounted flags file directly, so
  flagd-ui is not required.
- `DEMO_VERSION=latest` tags do exist on ghcr; initial pull failures were
  network flakiness (TLS timeouts, intermittent DNS), not missing tags.
  `docker compose pull --ignore-pull-failures` in repeated passes got all
  images. Docker caches layers, so just re-run.
- **This Docker Desktop VM has only 3.75GB RAM** (human has not raised it yet).
  Under load this causes: slow healthcheck timeouts (payment, ad), and worse,
  **Docker embedded DNS (127.0.0.11) i/o timeouts** — frontend sees
  `lookup astronomy-db ... i/o timeout`, making /api/products return 504/500
  intermittently. Homepage and most services work. **Fix: Docker Desktop
  Settings → Resources → Memory → 8GB, then restart the stack.**
- Storefront verified reachable: `http://localhost:8080` returns 200.
- Other projects' containers (sciencelab, krab-platform) share this VM and
  add pressure.

To restart the shop later (from `Desktop/opentelemetry-demo`):
```
docker compose -f compose.yaml -f compose.observability.yaml up -d
docker start opensearch grafana opamp-server flagd-ui telemetry-docs   # only if memory allows
```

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
