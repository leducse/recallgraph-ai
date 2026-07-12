# Implementation Log

## 2026-07-05: Phase 1 Local Scaffold

Goal: turn the RecallGraph AI concept into a real portfolio project with a
runnable local slice and production architecture documentation.

What was built:

- Project folder under `/Users/scottleduc/Projects/portfolio/recallgraph-ai`.
- `project_context.md` as the durable pickup point.
- Production-stack design document with current, target, validation, risk, and
  deferrable shortcut for each major layer.
- Learning guide for explaining RAG, multi-agent orchestration, LLM evaluation,
  and LLMOps.
- Stdlib-only Python package with:
  - domain models
  - public source adapter contracts
  - sample ingestion
  - in-memory hybrid retrieval
  - deterministic agent workflow
  - offline eval harness
  - CLI commands
  - unit tests
- Dependency-free local JSON API service matching the documented `/health`,
  `/sources`, `/query`, and `/evals/latest` contracts.

Validation run:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
PYTHONPATH=src python3 -m recallgraph_ai demo
PYTHONPATH=src python3 -m recallgraph_ai eval
```

Results:

- 17 unit tests passing.
- Demo returns a cited high-severity fire/burn brief with one grounded CPSC
  citation.
- Eval suite passes 3 of 3 sample cases with 1.0 mean expected-term coverage and
  1.0 mean source coverage.
- API service unit tests validate health, source status, query response,
  source-filter errors, and latest eval summary.

Quality improvement made during validation:

- Initial retrieval found broadly related records because words like "recalled"
  and "risk" appeared across multiple sources.
- Evidence verification was tightened so cited records must support the planned
  risk dimensions, such as `fire` and `burn` for the power-bank case.

Why the first slice is local-only:

- No credentials or cloud setup required.
- Deterministic tests make later LLM changes measurable.
- Keeps the production path open without hiding the core mechanics behind a
  vendor SDK.

## 2026-07-05: Phase 2 Storage And Fixture Ingestion

Goal: move the project from an in-memory RAG demo toward a production-shaped
system with durable records, raw source payloads, and a clear pgvector path.

What was built:

- `SQLiteRecallRepository` for local durable persistence of normalized records,
  evidence chunks, raw source payloads, and agent runs.
- Source-shaped CPSC, openFDA food, and NHTSA fixture payloads under
  `data/fixtures`.
- Fixture loader that normalizes source-shaped payloads through the same adapter
  contracts intended for live API responses.
- Postgres/pgvector migration at `db/migrations/001_init_pgvector.sql`.
- Docker Compose file for a local pgvector Postgres service.
- `store-demo` CLI command for sample-record persistence.
- `fixture-demo` CLI command for source-shaped fixture normalization and raw
  payload persistence.
- Storage design doc explaining local SQLite versus production pgvector.
- Idempotent raw-payload persistence based on a stable payload hash, so repeated
  fixture/backfill runs do not inflate distinct payload counts.

Validation run:

```bash
make validate
```

Results:

- 22 unit tests passing.
- Demo returns one grounded CPSC citation for the fire/burn query.
- Eval suite passes 3 of 3 sample cases with 1.0 mean expected-term coverage and
  1.0 mean source coverage.
- API service smoke tests pass.
- `store-demo` persists 4 normalized sample records and 8 chunks.
- `fixture-demo` persists 3 source-shaped fixture records, 6 chunks, and 3 raw
  payloads.

Next implementation slice:

1. Add a Postgres repository adapter behind the same storage interface.
2. Add non-Docker SQL/parameter mapping tests.
3. Validate the migration shape statically.
4. Ask before starting Docker for live migration validation.

## 2026-07-05: Phase 3 Postgres Storage Readiness

Goal: complete the Postgres storage readiness slice without expanding into
frontend, LangGraph, live fetching, auth, deployment, or CI/CD.

What was built:

- Bounded Phase 3 goal and external dependency gate in `docs/phase3_goal.md`.
- Optional `PostgresRecallRepository` with lazy `psycopg` imports so the local
  demo remains dependency-free.
- SQL/parameter builders for record upsert, evidence chunk upsert, raw payload
  insert, and agent run upsert.
- Optional `postgres` extra in `pyproject.toml`.
- Static migration checker in `src/recallgraph_ai/storage/migration_check.py`.
- `scripts/validate_migration.py` and `make migration-static`.
- `scripts/validate_live_migration.sh` and `make migration-live`, kept out of
  the default validation target because it requires Docker approval.
- Unit tests for Postgres SQL mapping and migration shape.

Validation run:

```bash
make validate
docker compose config
make migration-live
```

Results:

- 27 unit tests passing.
- Demo still returns one grounded CPSC citation for the fire/burn query.
- Eval suite passes 3 of 3 sample cases with 1.0 mean expected-term coverage and
  1.0 mean source coverage.
- API service smoke tests pass.
- `store-demo` persists 4 normalized sample records and 8 chunks.
- `fixture-demo` persists 3 source-shaped fixture records, 6 chunks, and 3 raw
  payloads.
- Static pgvector migration check passes.
- Docker Compose config check passes.
- Live pgvector migration check passes after Scott opened Docker Desktop:
  `pgvector` extension exists, six expected tables exist, `embedding` is a
  `vector` column, `text_search` is a `tsvector` column, and expected indexes
  exist.

External dependency gate:

- Live Docker/pgvector migration smoke is not part of `make validate`.
  It was run only after Scott opened Docker Desktop and approved continuing the
  Phase 3 validation.

Next implementation slice, after Scott approves Phase 4:

1. Run live pgvector migration smoke after Scott opens Docker Desktop.
2. Add bounded public API fetch commands that write cached fixtures.
3. Add LangGraph behind the current workflow interface.

## 2026-07-05: Phase 4 Bounded Public-Source Fixture Fetching

Goal: add the public-source fixture fetching path without allowing test-time
network calls or drifting into unrelated Phase 5 work.

What was built:

- Bounded Phase 4 goal and public API network gate in `docs/phase4_goal.md`.
- `FetchPlan` and fetch helpers in `src/recallgraph_ai/ingestion/fetcher.py`.
- Dry-run `fetch-fixture` CLI command for CPSC, openFDA, and NHTSA.
- Explicit `--allow-network` gate before writing live public API responses.
- Fake-fetch tests that write a source-shaped fixture and prove the existing
  fixture loader can normalize it.
- `make fetch-plan-smoke`, included in `make validate`, which prints a dry-run
  openFDA URL and output path without touching the network.

Validation run:

```bash
make validate
PYTHONPATH=src python3 -m recallgraph_ai fetch-fixture --source cpsc --product-name "power bank" --output-name demo-power-bank
PYTHONPATH=src python3 -m recallgraph_ai fetch-fixture --source nhtsa --make "Example Motors" --model Atlas --model-year 2025
```

Results:

- 32 unit tests passing.
- Demo still returns one grounded CPSC citation for the fire/burn query.
- Eval suite passes 3 of 3 sample cases with 1.0 mean expected-term coverage and
  1.0 mean source coverage.
- Dry-run fetch plans produce bounded CPSC, openFDA, and NHTSA URLs and fixture
  output paths.
- No live public API calls were made.

Next implementation slice, after Scott approves Phase 5:

1. Optionally run one approved live fixture fetch per source with
   `--allow-network`.
2. Replace the local HTTP wrapper with FastAPI while preserving the service
   contract.
3. Add LangGraph behind the current workflow interface.

## 2026-07-05: Phase 5 FastAPI Service Adapter

Goal: add the FastAPI service adapter without installing dependencies, starting
servers, or drifting into frontend, LangGraph, auth, deployment, or CI/CD.

What was built:

- Bounded Phase 5 goal and FastAPI dependency gate in `docs/phase5_goal.md`.
- Optional FastAPI app factory in `src/recallgraph_ai/api/fastapi_app.py`.
- Route specs for `/health`, `/sources`, `/query`, and `/evals/latest`.
- `serve-fastapi` CLI command that explains the optional dependency install path
  when FastAPI/Uvicorn are unavailable.
- Optional `api` dependency extra in `pyproject.toml`.
- Tests that validate route contracts without FastAPI installed.
- SQLite connection lifecycle cleanup so local storage validation closes
  database connections cleanly.

Validation run:

```bash
make validate
PYTHONPATH=src python3 -m recallgraph_ai serve-fastapi --help
```

Results:

- 35 tests passing, 1 FastAPI runtime test skipped because FastAPI is not
  installed.
- Demo still returns one grounded CPSC citation for the fire/burn query.
- Eval suite passes 3 of 3 sample cases with 1.0 mean expected-term coverage and
  1.0 mean source coverage.
- API service and FastAPI route-contract smoke tests pass.
- No packages were installed and no dev server was started.

Next implementation slice, after Scott approves Phase 6:

1. Install optional API dependencies with `python -m pip install -e '.[api]'`
   and run FastAPI smoke tests.
2. Optionally run one approved live fixture fetch per source with
   `--allow-network`.
3. Add LangGraph behind the current workflow interface.

## 2026-07-05: Phase 6 LangGraph Adapter Readiness

Goal: add LangGraph orchestration readiness without installing dependencies,
starting servers, adding model calls, or changing the deterministic eval
baseline.

What was built:

- Bounded Phase 6 goal and LangGraph dependency gate in `docs/phase6_goal.md`.
- Optional `langgraph_adapter.py` that exposes the current agent workflow as a
  graph contract.
- Lazy LangGraph runtime wrapper around the existing planner, retrieval agent,
  evidence verifier, risk scorer, and report writer.
- `agent-graph` CLI command and `make agent-graph-smoke` validation target.
- Optional `agents` dependency extra in `pyproject.toml`.
- Tests that validate the graph sequence, JSON-serializable contract, initial
  state, explicit missing-dependency error, and runtime path when LangGraph is
  installed.

Validation run:

```bash
make validate
PYTHONPATH=src python3 -m unittest tests.test_langgraph_adapter
PYTHONPATH=src python3 -m recallgraph_ai agent-graph
```

Results:

- Full validation passes with 40 tests and 2 expected runtime-dependency skips.
- LangGraph adapter tests pass with 1 runtime test skipped because LangGraph is
  not installed.
- Demo still returns one grounded CPSC citation for the fire/burn query.
- Eval suite passes 3 of 3 sample cases with 1.0 mean expected-term coverage and
  1.0 mean source coverage.
- Graph contract prints the five-node workflow and four ordered edges.
- No packages were installed and no external services were started.

Next implementation slice, after Scott approves Phase 7:

1. Install optional API dependencies with `python -m pip install -e '.[api]'`
   and run FastAPI smoke tests.
2. Install optional agent dependencies with
   `python -m pip install -e '.[agents]'` and run LangGraph runtime smoke tests.
3. Optionally run one approved live fixture fetch per source with
   `--allow-network`.

## 2026-07-05: Phase 7 LLMOps Trace And Eval Export Readiness

Goal: add concrete LLMOps artifacts without installing observability
dependencies, starting services, calling model providers, or making live public
API calls.

What was built:

- Bounded Phase 7 goal and observability dependency gate in
  `docs/phase7_goal.md`.
- `src/recallgraph_ai/ops/telemetry.py` with deterministic trace envelopes,
  JSONL span export, and eval gate reports.
- `trace-demo` CLI command for JSON or JSONL trace output.
- `eval-report` CLI command for CI-style quality gate output.
- `make trace-smoke` and `make eval-report-smoke`, both included in
  `make validate`.
- Unit tests for trace schema, span order, JSONL export, and eval gate status.

Validation run:

```bash
make validate
PYTHONPATH=src python3 -m unittest tests.test_telemetry
PYTHONPATH=src python3 -m recallgraph_ai trace-demo --format jsonl
PYTHONPATH=src python3 -m recallgraph_ai eval-report
```

Results:

- Full validation passes with 43 tests and 2 expected runtime-dependency skips.
- Telemetry tests pass.
- Trace export emits one root workflow span plus one span per agent decision.
- Eval report returns `gate_status: pass` for the sample eval suite.
- No packages were installed, no dev server was started, and no live network
  calls were made.

Next implementation slice, after Scott approves Phase 8:

1. Add CI workflow files that run the existing dependency-free validation path.
2. After explicit approval, install optional API or agent dependencies for
   runtime smoke tests.

## 2026-07-05: Phase 8 CI Validation Readiness

Goal: add a dependency-free CI validation workflow without pushing to GitHub,
running remote Actions, installing optional dependencies, deploying, or adding
live API/cloud behavior.

What was built:

- Bounded Phase 8 goal in `docs/phase8_goal.md`.
- GitHub Actions workflow at `.github/workflows/validate.yml`.
- Local CI workflow guard in `scripts/validate_ci_workflow.py`.
- `make ci-config-smoke`, included in `make validate`.
- Tests proving the workflow runs `make validate` and does not include
  `--allow-network`, `migration-live`, or secret references.

Validation run:

```bash
python3 scripts/validate_ci_workflow.py
PYTHONPATH=src python3 -m unittest tests.test_ci_workflow
make validate
```

Results:

- CI workflow guard passes locally.
- CI workflow unit tests pass.
- Full validation passes with the CI config smoke check included.
- No package dependencies were installed, no remote GitHub Actions were run, and
  no remote repository state was changed.

Next implementation slice, after Scott approves Phase 9:

1. Add a small workbench UI or CLI report bundle for portfolio review.
2. After explicit approval, push to GitHub and observe the validation workflow.
3. After explicit approval, install optional API or agent dependencies for
   runtime smoke tests.

## 2026-07-05: Phase 9 Portfolio Review Bundle

Goal: create a reproducible local artifact bundle for portfolio review and
interview prep without starting servers, installing optional dependencies,
running live APIs, using Docker, pushing to GitHub, or deploying.

What was built:

- Bounded Phase 9 goal in `docs/phase9_goal.md`.
- `src/recallgraph_ai/ops/portfolio_bundle.py` bundle generator.
- `portfolio-bundle` CLI command.
- `make portfolio-bundle-smoke`, included in `make validate`.
- Tests proving the bundle writes manifest, brief, eval, trace, graph, source,
  and Markdown summary artifacts.

Validation run:

```bash
PYTHONPATH=src python3 -m unittest tests.test_portfolio_bundle
PYTHONPATH=src python3 -m recallgraph_ai portfolio-bundle --output-dir outputs/portfolio_review
```

Results:

- Bundle test passes.
- Bundle manifest reports `eval_gate_status: pass`, 1 citation, 3 eval cases,
  and 6 trace spans.
- Generated outputs are written under ignored `outputs/`.
- No package dependencies were installed, no server was started, and no live
  network calls were made.

Next implementation slice, after Scott approves Phase 10:

1. Add a small static or Next.js analyst workbench UI.
2. After explicit approval, push to GitHub and observe the validation workflow.
3. After explicit approval, install optional API or agent dependencies for
   runtime smoke tests.

## 2026-07-05: Phase 10 Static Analyst Workbench Artifact

Goal: add a generated static HTML workbench to the portfolio bundle without
installing frontend dependencies, starting a dev server, fetching CDN assets, or
claiming the artifact is the final production UI.

What was built:

- Bounded Phase 10 goal in `docs/phase10_goal.md`.
- `workbench.html` generation inside `portfolio-bundle`.
- Tabbed review sections for risk brief, eval gates, agent trace, graph
  contract, source specs, and bundle artifacts.
- Bundle tests covering the generated workbench artifact.

Validation run:

```bash
PYTHONPATH=src python3 -m unittest tests.test_portfolio_bundle
PYTHONPATH=src python3 -m recallgraph_ai portfolio-bundle --output-dir outputs/portfolio_review
```

Results:

- Portfolio bundle test passes.
- Bundle manifest includes `workbench: workbench.html`.
- Static workbench is written under ignored `outputs/portfolio_review`.
- No Node, React, browser tooling, dev server, CDN asset, or external API was
  used.

Next implementation slice, after Scott approves Phase 11:

1. Add a production workbench UI backed by the API.
2. After explicit approval, push to GitHub and observe the validation workflow.
3. After explicit approval, install optional API or agent dependencies for
   runtime smoke tests.

## 2026-07-05: Phase 11 API Rate Limiting Readiness

Goal: move rate limiting from documentation into shared local API behavior
without adding Redis, API gateway dependencies, auth providers, servers,
deployment, or remote infrastructure.

What was built:

- Bounded Phase 11 goal in `docs/phase11_goal.md`.
- `RequestContext` and response headers for request IDs.
- `src/recallgraph_ai/api/rate_limit.py` with fixed-window policy and
  in-memory limiter.
- Shared service-layer enforcement for `POST /query` and `GET /evals/latest`.
- Stdlib server and optional FastAPI adapter pass client/request metadata into
  the shared service.
- Tests for `429 rate_limited`, retry headers, per-client isolation, and window
  reset behavior.

Validation run:

```bash
PYTHONPATH=src python3 -m unittest tests.test_rate_limit
PYTHONPATH=src python3 -m unittest tests.test_api_service tests.test_fastapi_app
```

Results:

- Rate-limit tests pass.
- Existing API service and FastAPI contract tests pass.
- No packages were installed and no server was started.

Next implementation slice, after Scott approves Phase 12:

1. Add source-fetch backoff/budget policies for public API ingestion.
2. Add a production workbench UI backed by the API.
3. After explicit approval, install optional API or agent dependencies for
   runtime smoke tests.

## 2026-07-05: Phase 12 Public Source Fetch Budget And Backoff

Goal: add source API quota and backoff controls before any approved live public
fixture fetches are used.

What was built:

- Bounded Phase 12 goal in `docs/phase12_goal.md`.
- Source fetch policy for CPSC, openFDA food/device/drug, and NHTSA.
- In-memory source fetch budget with per-request caps, daily units, and minimum
  interval backoff.
- Dry-run `fetch-fixture` output now includes budget decision metadata.
- Live fetch helper checks the budget before network access.
- Tests for limit capping, fake fetch normalization, backoff, daily budget
  exhaustion, and overlarge requests.

Validation run:

```bash
PYTHONPATH=src python3 -m unittest tests.test_fetcher
PYTHONPATH=src python3 -m recallgraph_ai fetch-fixture --source openfda_food --search 'recalling_firm:"North Valley Foods"' --limit 1 --output-name north-valley-foods
```

Results:

- Fetcher tests pass.
- Dry-run fetch plan prints URL, output path, requested units, and budget
  decision.
- No live public API call was made.

Next implementation slice, after Scott approves Phase 13:

1. Add source freshness/runbook checks for dependency outage handling.
2. Add a production workbench UI backed by the API.
3. After explicit approval, install optional API or agent dependencies for
   runtime smoke tests.

## 2026-07-05: Phase 13 Source Freshness And Degraded Mode

Goal: add dependency-free availability behavior for source freshness, stale
caches, missing fixtures, and degraded public-source readiness.

What was built:

- Bounded Phase 13 goal in `docs/phase13_goal.md`.
- `src/recallgraph_ai/ops/availability.py` with source readiness inspection.
- `source-health` CLI command and `make source-health-smoke`.
- `/health` now reports liveness separately from source readiness.
- `/sources` now includes per-source freshness, fixture counts, record counts,
  reasons, and degraded-mode flags.
- Tests for cached source status, stale fixtures, malformed fixtures, and API
  readiness metadata.

Validation run:

```bash
PYTHONPATH=src python3 -m unittest tests.test_availability
PYTHONPATH=src python3 -m unittest tests.test_api_service
PYTHONPATH=src python3 -m recallgraph_ai source-health
make validate
```

Results:

- Availability tests pass.
- API service tests pass.
- Source health smoke reports three ready cached sources and one missing
  `openfda_device` fixture, so readiness is degraded while process liveness
  remains ok.
- Later superseded in Phase 22: cached fixtures now cover all four configured
  sources and source health reports `ok`.
- Full validation passes with 53 tests and 2 expected optional-dependency
  skips.
- No package dependencies were installed, no server was started, no Docker
  command was run, and no live public API call was made.

Next implementation slice:

1. Add a production workbench UI backed by the API after Scott approves the
   frontend dependency path.
2. After explicit approval, install optional API or agent dependencies for
   runtime smoke tests.
3. Add persistent source freshness/quota state once ingestion workers exist.

## 2026-07-05: Phase 14 API-Backed Analyst Workbench

Goal: add a usable local workbench backed by the real API contracts without
installing frontend dependencies or starting a dev server.

What was built:

- Bounded Phase 14 goal in `docs/phase14_goal.md`.
- `src/recallgraph_ai/api/workbench.py` renderer for a dependency-free
  analyst workbench.
- `GET /workbench` route in the shared API service.
- Stdlib server response handling for `text/html` responses while preserving
  JSON endpoints.
- Optional FastAPI route spec and route wrapper for `/workbench`.
- Workbench UI sections for query, source readiness, cited brief, trace, evals,
  and raw payload inspection.
- Tests for the workbench HTML contract, API service route, and FastAPI route
  spec.
- `make workbench-smoke`, included in `make validate`.

Validation run:

```bash
PYTHONPATH=src python3 -m unittest tests.test_workbench
PYTHONPATH=src python3 -m unittest tests.test_api_service tests.test_fastapi_app
make validate
```

Results:

- Workbench tests pass.
- API service and FastAPI contract tests pass with one expected optional
  FastAPI runtime skip when FastAPI is not installed.
- Full validation passes with 55 tests and 2 expected optional-dependency
  skips.
- No package dependencies were installed, no server was started, no Docker
  command was run, and no browser automation was started.

Next implementation slice:

1. After explicit approval, start the local server and inspect
   `http://127.0.0.1:8088/workbench`.
2. After explicit approval, add a production Next.js workbench and Playwright
   checks.
3. Add a UI-specific eval/demo walkthrough once browser verification is
   approved.

## 2026-07-05: Phase 15 Workbench Runtime Verification

Goal: verify the API-backed workbench as a running localhost app and capture
browser-observable issues before moving to a production frontend stack.

What was built:

- Bounded Phase 15 goal in `docs/phase15_goal.md`.
- `scripts/validate_workbench_runtime.py` for probing an already-running local
  server.
- `make workbench-runtime-smoke`, intentionally left out of default
  `make validate`.
- Quiet `GET /favicon.ico` handling to avoid noisy browser console errors.
- Deterministic initial `Risk Brief` tab selection.
- Mobile CSS adjustment so query controls stack instead of bottom-aligning next
  to the source filter list.

Runtime verification performed:

- Started `PYTHONPATH=src python3 -m recallgraph_ai serve --port 8088` after
  local server approval.
- Ran `python3 scripts/validate_workbench_runtime.py` after localhost probe
  approval.
- Loaded `http://127.0.0.1:8088/workbench` in Playwright.
- Verified default risk brief visibility for the `DemoPower` cited answer.
- Changed the query to an allergen/peanut question and verified the visible
  brief updated with the granola/allergen evidence.
- Resized to a 390 px mobile viewport and inspected stacked controls plus
  visible cited evidence.
- Checked browser console: 0 errors, 0 warnings in the clean verification tab.
- Checked network requests: `/workbench`, `/health`, `/sources`,
  `/evals/latest`, and `/query` returned 200.
- Captured a mobile screenshot artifact through Playwright.
- Full validation passes with 56 tests and 2 expected optional-dependency
  skips.

Next implementation slice:

1. Add project-owned Playwright tests after frontend dependency approval.
2. Add the production Next.js analyst workbench after frontend dependency
   approval.

## 2026-07-05: Phase 16 Security Posture And Data Boundaries

Goal: make security posture explicit and testable without pretending the local
portfolio demo has production auth, RLS, hosted audit logs, or secret
management.

What was built:

- Bounded Phase 16 goal in `docs/phase16_goal.md`.
- Threat model in `docs/security_threat_model.md`.
- `src/recallgraph_ai/security/policy.py` with data boundaries, controls,
  open production gaps, and allowlisted secret-like scanning.
- `security-report` CLI command.
- `scripts/validate_security_posture.py` guard.
- `make security-smoke`, included in `make validate`.
- Tests for report status, explicit non-production readiness, scanner behavior,
  and current repo validation.

Validation run:

```bash
PYTHONPATH=src python3 -m unittest tests.test_security_policy
PYTHONPATH=src python3 -m recallgraph_ai security-report --scan-root .
PYTHONPATH=src python3 scripts/validate_security_posture.py
make validate
```

Results:

- Security policy tests pass.
- Security report marks `production_ready: false`.
- Current controls for credential-free default, public-data-only boundaries,
  external action gates, and input/output safety pass.
- Auth/RLS and audit logging are explicitly deferred.
- Allowlisted scan finds 0 secret-like values in source, scripts, docs, config,
  and workflow files.
- Full validation passes with 59 tests and 2 expected optional-dependency
  skips.

Next implementation slice:

1. Add hosted auth/RLS only after a hosted multi-user scope exists.
2. Add dependency scanning once optional production dependencies are approved.

## 2026-07-06: Phase 17 Performance Budget And Local Load Model

Goal: make scaling and LLMOps latency claims measurable without adding Docker,
hosted telemetry, optional dependencies, or external services.

What was built:

- Bounded Phase 17 goal in `docs/phase17_goal.md`.
- Performance budget explainer in `docs/performance_budget.md`.
- `src/recallgraph_ai/ops/performance.py` with benchmark cases, nearest-rank
  percentile calculation, p50/p95/mean/max latency metrics, success-rate gates,
  and JSON-ready reports.
- `perf-report` CLI command.
- `scripts/validate_performance_budget.py` guard.
- `make perf-smoke`, included in `make validate`.
- Tests for percentile math, explicit budget failure, and report shape.

Validation run:

```bash
PYTHONPATH=src python3 -m unittest tests.test_performance
PYTHONPATH=src python3 -m recallgraph_ai perf-report --iterations 5
PYTHONPATH=src python3 scripts/validate_performance_budget.py
make validate
```

Results:

- Performance tests pass.
- Local report passed 3 benchmark cases over 15 total iterations.
- A standalone performance validator run showed 100% success, max p95 latency
  of 0.093 ms, mean latency of 0.046 ms, and 0 failing cases.
- The configured budget is p95 <= 250 ms, mean <= 100 ms, and success rate =
  100%.
- Full validation passes with 62 tests and 2 expected optional-dependency
  skips.

Next implementation slice:

1. Add API concurrency benchmarks once a hosted or Docker-backed runtime exists.
2. Add ingestion backfill benchmarks once workers or a persistent queue exist.

## 2026-07-06: Phase 18 Citation Faithfulness Evaluation

Goal: make RAG answer faithfulness explicit and testable before replacing the
deterministic report writer with an LLM.

What was built:

- Bounded Phase 18 goal in `docs/phase18_goal.md`.
- Faithfulness explainer in `docs/faithfulness_eval.md`.
- `src/recallgraph_ai/evaluation/faithfulness.py` with gates for unsupported
  controlled risk terms, unlinked source mentions, and citation trace coverage.
- `faithfulness-report` CLI command.
- `scripts/validate_faithfulness_report.py` guard.
- `make faithfulness-smoke`, included in `make validate`.
- Portfolio bundle artifact `faithfulness_report.json`.
- Workbench summary of citation faithfulness gates and cases.
- Tests for passing sample cases, unsupported risk terms, unlinked source
  mentions, current-repo validation, and portfolio bundle integration.

Validation run:

```bash
PYTHONPATH=src python3 -m unittest tests.test_faithfulness tests.test_portfolio_bundle tests.test_telemetry
PYTHONPATH=src python3 -m recallgraph_ai faithfulness-report
PYTHONPATH=src python3 scripts/validate_faithfulness_report.py
make validate
```

Results:

- Focused faithfulness, portfolio bundle, and telemetry tests pass.
- Faithfulness report passes 3 sample cases.
- Unsupported controlled risk terms: 0.
- Unlinked source mentions: 0.
- Mean trace coverage: 1.0.
- Full validation passes with 66 tests and 2 expected optional-dependency
  skips.

Next implementation slice:

1. Add retrieval recall@k/MRR once a larger labeled fixture set exists.
2. Add model-judge faithfulness only after model/provider dependencies are
   explicitly approved.

## 2026-07-06: Phase 19 Retrieval Quality Evaluation

Goal: make retrieval quality measurable before answer generation, so bad RAG
behavior can be attributed to retrieval, answer writing, or faithfulness
separately.

What was built:

- Bounded Phase 19 goal in `docs/phase19_goal.md`.
- Retrieval eval explainer in `docs/retrieval_eval.md`.
- Labeled retrieval cases in `data/sample/retrieval_cases.json`.
- `src/recallgraph_ai/evaluation/retrieval.py` with recall@k, reciprocal rank,
  first relevant rank, retrieved-record IDs, and missed-record diagnostics.
- `retrieval-report` CLI command.
- `scripts/validate_retrieval_report.py` guard.
- `make retrieval-smoke`, included in `make validate`.
- Portfolio bundle artifact `retrieval_report.json`.
- Workbench summary of retrieval gates and retrieval cases.
- Tests for passing sample cases, missed expected records, current-repo
  validation, and portfolio bundle integration.

Validation run:

```bash
PYTHONPATH=src python3 -m unittest tests.test_retrieval_eval tests.test_portfolio_bundle
PYTHONPATH=src python3 -m recallgraph_ai retrieval-report
PYTHONPATH=src python3 scripts/validate_retrieval_report.py
make validate
```

Results:

- Focused retrieval and portfolio bundle tests pass.
- Retrieval report passes 4 labeled sample cases.
- Mean recall@k: 1.0.
- Mean reciprocal rank: 1.0.
- Missed expected records: 0.
- Full validation passes with 69 tests and 2 expected optional-dependency
  skips.

Next implementation slice:

1. Add larger labeled retrieval samples after approved live fixture fetches.
2. Add vector-similarity parity and explain-plan checks after embeddings and a
   larger corpus exist.

## 2026-07-06: Phase 20 Release Readiness Gate

Goal: aggregate the existing local gates into one operator-facing readiness
report that distinguishes local portfolio demo readiness from hosted production
readiness.

What was built:

- Bounded Phase 20 goal in `docs/phase20_goal.md`.
- Readiness explainer in `docs/release_readiness.md`.
- `src/recallgraph_ai/ops/readiness.py` with required, advisory, and deferred
  readiness gates.
- `readiness-report` CLI command.
- `scripts/validate_readiness_report.py` guard.
- `make readiness-smoke`, included in `make validate`.
- Portfolio bundle artifact `readiness_report.json`.
- Workbench readiness section.
- Tests for current local demo readiness, required-gate failure summary, and
  current-repo validation.

Validation run:

```bash
PYTHONPATH=src python3 -m unittest tests.test_readiness tests.test_portfolio_bundle
PYTHONPATH=src python3 -m recallgraph_ai readiness-report --project-root .
PYTHONPATH=src python3 scripts/validate_readiness_report.py
make validate
```

Results:

- Focused readiness and portfolio bundle tests pass.
- `local_demo_ready: true`.
- `production_ready: false`.
- Required gates passed: 5 / 5.
- Phase 20 still had a `source_fixture_health` advisory; Phase 22 cleared it.
- Deferred gates: 1 (`hosted_security_controls`).
- Full validation passes with 72 tests and 2 expected optional-dependency skips.

Next implementation slice:

1. Source fixture coverage for `openfda_device` was completed in Phase 22.
2. Add hosted production readiness gates only after hosted auth, RLS, audit
   logs, backup restore drills, and observability exist.

## 2026-07-06: Phase 21 Docker Pgvector Retrieval Parity

Goal: prove the target Postgres/pgvector retrieval path with a live Docker
database while keeping default local validation dependency-free.

What was built:

- Bounded Phase 21 goal in `docs/phase21_goal.md`.
- Pgvector parity explainer in `docs/pgvector_parity.md`.
- `scripts/validate_pgvector_parity.py` with sample seeding, schema checks, SQL
  retrieval ranking, and JSON report output.
- `make pgvector-parity`, intentionally excluded from default `make validate`.
- Saved report artifact at `outputs/pgvector_parity_report.json`.
- Tests for seed SQL generation, query semantics, ranking failure detection, and
  report pass/fail shape.

Validation run:

```bash
PYTHONPATH=src python3 -m unittest tests.test_pgvector_parity
PYTHONPATH=src python3 -m unittest tests.test_retrieval_eval tests.test_pgvector_parity
make pgvector-parity
make validate
```

Results:

- Pgvector extension exists in the local Postgres container.
- `evidence_chunks.embedding` is `vector`.
- `evidence_chunks.text_search` is `tsvector`.
- Seeded records: 4.
- Seeded chunks: 8.
- Retrieval parity cases passed: 4 / 4.
- Mean recall@k: 1.0.
- Mean reciprocal rank: 1.0.
- Default validation remains Docker-free and passes with 76 tests and 2 expected
  optional-dependency skips.

Important learning:

- The first live run failed the NHTSA case because `plainto_tsquery` required
  every query term to match. The local retriever uses token overlap, so the
  parity validator now builds an OR-shaped `to_tsquery` from the same tokenizer.

Next implementation slice:

1. Add vector-similarity parity after embeddings/model dependencies are
   explicitly approved.
2. Add index explain checks and database latency budgets once the corpus is
   larger than the sample set.

## 2026-07-06: Phase 22 Source Fixture Coverage Closure

Goal: close the remaining local source-health advisory by adding cached fixture
coverage for the configured openFDA device source.

What was built:

- Bounded Phase 22 goal in `docs/phase22_goal.md`.
- Source-shaped openFDA device fixture at
  `data/fixtures/openfda_device/infusion_pump_battery.json`.
- Fixture normalization test for openFDA device.
- Updated fixture-directory and raw-payload persistence tests for four sources.
- Updated source availability expectations for 4 / 4 ready sources.
- Updated readiness expectation for 0 advisory warnings.

Validation run:

```bash
PYTHONPATH=src python3 -m unittest tests.test_fixtures tests.test_availability
PYTHONPATH=src python3 -m recallgraph_ai source-health
PYTHONPATH=src python3 scripts/validate_readiness_report.py
make validate
```

Results:

- Source health status: `ok`.
- Ready sources: 4 / 4.
- Missing sources: 0.
- Stale sources: 0.
- Readiness advisory warnings: 0.
- Full validation passes with 77 tests and 2 expected optional-dependency skips.

Next implementation slice:

1. Add live-source fixture refresh only after explicit network approval.
2. Persist source freshness and quota state once workers or Redis exist.

## 2026-07-06: Phase 23 Local Recovery Drill

Goal: add a dependency-free local recovery drill that proves backup artifact
creation, restore completeness, and restored RAG usability.

What was built:

- Bounded Phase 23 goal in `docs/phase23_goal.md`.
- Recovery explainer in `docs/recovery_drill.md`.
- `src/recallgraph_ai/ops/recovery.py` with SQLite snapshot export, restore,
  source/restored stats comparison, and restored-query validation.
- `recovery-drill` CLI command.
- `scripts/validate_recovery_drill.py` guard.
- `make recovery-smoke`, included in `make validate`.
- Tests for full local recovery drill and direct snapshot restore.
- Generated artifacts: `outputs/recovery_report.json` and
  `outputs/recovery_snapshot.json`.

Validation run:

```bash
PYTHONPATH=src python3 -m unittest tests.test_recovery
PYTHONPATH=src python3 -m recallgraph_ai recovery-drill --project-root . --report-path outputs/recovery_report.json
PYTHONPATH=src python3 scripts/validate_recovery_drill.py
make recovery-smoke
make validate
```

Results:

- Recovery gate status: pass.
- Source records/restored records: 4 / 4.
- Source chunks/restored chunks: 8 / 8.
- Source raw payloads/restored raw payloads: 4 / 4.
- Snapshot table coverage: `recall_records`, `evidence_chunks`,
  `source_payloads`, `agent_runs`, and `eval_runs`.
- Restored query severity: high.
- Restored query first citation source: CPSC.
- Full validation passes with 79 tests and 2 expected optional-dependency skips.

Next implementation slice:

1. Add hosted Postgres backup/restore drill after hosted or managed Postgres
   exists.
2. Add object-storage backup policy once PDFs/images/raw artifacts exist outside
   SQLite fixtures.

## 2026-07-06: Phase 24 Local Audit-Event Trail

Goal: add a dependency-free audit-event trail that proves important local
actions produce incident-review evidence without storing raw prompts, answers,
request bodies, tokens, or secrets.

What was built:

- Bounded Phase 24 goal in `docs/phase24_goal.md`.
- Audit explainer in `docs/audit_trail.md`.
- `src/recallgraph_ai/ops/audit.py` with JSONL audit events, metadata
  redaction, required-action gates, schema/outcome validation, and local audit
  drill.
- Optional audit hooks in `src/recallgraph_ai/api/service.py`.
- `audit-drill` CLI command.
- `scripts/validate_audit_drill.py` guard.
- `make audit-smoke`, included in `make validate`.
- Tests for audit metadata sanitization, API success events, and API validation
  error events.
- Security posture now marks audit logging as `partial`: local audit evidence
  exists, hosted audit storage is still deferred.
- Generated artifacts: `outputs/audit_events.jsonl`,
  `outputs/audit_report.json`, and `outputs/audit_recovery_snapshot.json`.

Validation run:

```bash
PYTHONPATH=src python3 -m unittest tests.test_audit tests.test_api_service tests.test_security_policy
PYTHONPATH=src python3 -m recallgraph_ai audit-drill --project-root . --report-path outputs/audit_report.json
PYTHONPATH=src python3 scripts/validate_audit_drill.py
make audit-smoke
make validate
```

Results:

- Audit gate status: pass.
- Events written: 5.
- Covered actions: `api.health_checked`, `api.query_answered`,
  `api.eval_latest_read`, `readiness.report_generated`, and
  `recovery.drill_completed`.
- Missing required actions: 0.
- Prohibited metadata keys: 0.
- Invalid schema events: 0.
- Invalid outcomes: 0.
- Focused validation passes with 13 tests.
- Full validation passes with 82 tests and 2 expected optional-dependency skips.

Next implementation slice:

1. Add hosted audit-sink integration only after auth, tenants, and hosted
   storage exist.
2. Add larger audit coverage once user sessions, admin actions, saved
   investigations, and ingestion workers exist.

## 2026-07-06: Phase 25 Idempotent Local Backfill

Goal: add a dependency-free local fixture backfill drill that proves source
coverage, idempotent reruns, raw payload persistence, and ingestion run history.

What was built:

- Bounded Phase 25 goal in `docs/phase25_goal.md`.
- Backfill explainer in `docs/backfill_drill.md`.
- `src/recallgraph_ai/ingestion/backfill.py` with a fixture backfill runner,
  source coverage checks, idempotent rerun validation, and run-history summary.
- `backfill-drill` CLI command.
- `scripts/validate_backfill_drill.py` guard.
- `make backfill-smoke`, included in `make validate`.
- `ingestion_runs` table in SQLite and the Postgres-shaped migration.
- Postgres SQL mapping for ingestion-run history.
- Recovery snapshot table list updated to include `ingestion_runs`.
- Tests for idempotent local backfill and Postgres ingestion-run mapping.
- Generated artifacts: `outputs/backfill_report.json` and
  `data/local/backfill.sqlite`.

Validation run:

```bash
PYTHONPATH=src python3 -m unittest tests.test_backfill tests.test_storage tests.test_recovery tests.test_postgres_repo
PYTHONPATH=src python3 -m recallgraph_ai backfill-drill --report-path outputs/backfill_report.json
PYTHONPATH=src python3 scripts/validate_backfill_drill.py
PYTHONPATH=src python3 scripts/validate_migration.py
make backfill-smoke
make validate
```

Results:

- Backfill gate status: pass.
- Configured source coverage: 4 / 4.
- First run stats: 4 records, 8 chunks, 4 raw payloads.
- Second run stats: 4 records, 8 chunks, 4 raw payloads.
- Idempotent rerun: pass.
- Ingestion run history rows: 2.
- Focused validation passes with 10 tests.
- Full validation passes with 85 tests and 2 expected optional-dependency skips.

Next implementation slice:

1. Stop adding production slices unless Scott explicitly approves a new one.
2. Package the portfolio story: architecture diagram, recruiter-facing demo
   script, README polish, and resume/interview bullets.
