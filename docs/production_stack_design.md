# Production Stack Design: RecallGraph AI

Project mode: portfolio with productionization patterns.

The current goal is a credible local build that teaches the architecture and can
grow into a production AI engineering system. The rule for this phase is:
anything built now must keep the production path open, but cloud resources,
credentials, and expensive model calls are deferred.

## 1. Frontend Foundations

- Current choice or missing decision: generated static workbench artifact exists
  inside the portfolio bundle, and the local API now serves a dependency-free
  `/workbench` route backed by the real service contracts; no production
  Next.js app yet.
- Production target: Next.js analyst workbench with query page, evidence panel,
  source status, eval dashboard, and trace viewer.
- Validation or test needed: bundle tests verify `workbench.html` is generated,
  service tests verify `/workbench`, and workbench tests verify API contract
  references; browser verification has exercised page load, default query,
  updated query, clean console/network checks, and mobile layout. Next add
  project-owned Playwright smoke tests for evidence expansion, loading states,
  error states, responsive layout, and accessibility after frontend dependency
  approval.
- Risk if skipped: the project looks like a backend script rather than a usable
  AI product.
- Deferrable shortcut: CLI output, portfolio bundle, and generated static
  workbench are acceptable while the backend contracts stabilize.

## 2. APIs And Backend Logic

- Current choice or missing decision: Python package, CLI, dependency-free
  local JSON API service with request context and in-memory rate limiting,
  optional FastAPI adapter, deterministic agent workflow, optional LangGraph
  graph adapter, and dependency-free trace/retrieval/eval/faithfulness export
  commands, release readiness reporting, plus portfolio bundle, static
  workbench generation, served API-backed workbench route, and source readiness
  metadata, plus an idempotent fixture backfill drill with ingestion run
  history; API contracts are documented in
  `docs/api_contracts.md`.
- Production target: FastAPI service with `/query`, `/sources`, `/evals`,
  `/records`, and `/health` endpoints; Pydantic request/response schemas;
  background ingestion jobs; clear error model and pagination.
- Validation or test needed: API contract tests, FastAPI route-contract tests,
  LangGraph graph-contract tests, trace/retrieval/eval/faithfulness export
  tests, request validation tests, rate-limit tests, source-readiness tests,
  aggregate readiness tests, backfill idempotency tests, and error-path tests
  are implemented; next add runtime FastAPI and LangGraph smoke tests after
  optional dependencies are approved.
- Risk if skipped: UI, agents, and eval harness will couple directly to internal
  code and become hard to evolve.
- Deferrable shortcut: keep the stdlib API service as the source of truth and
  keep FastAPI optional until dependencies are approved.

## 3. Database And Storage

- Current choice or missing decision: local JSON sample data, source-shaped
  fixtures, SQLite durable repository, optional Postgres adapter,
  Postgres/pgvector migration, static migration checker, Docker Compose dev
  database definition, Docker-backed pgvector retrieval parity check, and local
  SQLite export/restore recovery drill. SQLite and Postgres-shaped schemas now
  include `ingestion_runs` for backfill run history.
- Production target: Postgres for normalized records, pgvector for embeddings,
  object storage for raw PDFs/images/source payloads, migration files, seed
  fixtures, and lifecycle rules.
- Validation or test needed: SQLite repository tests, Postgres SQL mapping
  tests, static migration shape checks, container-backed migration smoke, sample
  seed-data checks, pgvector retrieval parity, and local restore drill are
  implemented; backfill idempotency and ingestion-run mapping tests are also
  implemented; next add index explain checks, embedding backfill tests,
  vector-similarity parity, and hosted Postgres restore drills.
- Risk if skipped: no durable state, no scalable retrieval, and no credible
  ingestion history.
- Deferrable shortcut: SQLite plus fixtures are fine for local portfolio
  development while live Postgres validation and object storage are deferred.

## 4. Auth And Permissions

- Current choice or missing decision: none.
- Production target: authenticated analyst workspace with roles for viewer,
  analyst, admin, and service account; tenant/org model only if the product
  becomes multi-customer.
- Validation or test needed: permission tests for record access, eval exports,
  admin-only source controls, and service-token ingestion writes.
- Risk if skipped: public demo is fine, but any real customer/team deployment
  would expose sensitive investigation notes or private saved questions.
- Deferrable shortcut: leave auth out until a UI or hosted API exists.

## 5. Hosting And Deploy

- Current choice or missing decision: local only.
- Production target: containerized service on ECS/Fargate, Fly.io, Render, or
  similar; preview environment; managed Postgres; object storage; explicit
  secrets management; rollback plan.
- Validation or test needed: container build, health checks, smoke tests,
  environment config checks, and deployment rollback runbook.
- Risk if skipped: demo remains laptop-bound and cannot show production hygiene.
- Deferrable shortcut: Docker Compose first, cloud deploy later.

## 6. Cloud And Compute

- Current choice or missing decision: local process with optional local HTTP
  server, optional LangGraph runtime wrapper, dependency-free source
  freshness/degraded-mode reporting, and cached fixture coverage for all four
  configured local sources, plus a dependency-free local fixture backfill drill
  that proves all-source coverage, idempotent reruns, and run history.
- Production target: API service, ingestion workers, scheduled jobs, queue for
  embedding/extraction tasks, and rate-limited source fetchers.
- Validation or test needed: local source fetch budget/backoff,
  source freshness/degraded-mode tests, fixture coverage checks, and backfill
  idempotency checks are implemented; next add queue retry/DLQ tests,
  persistent source quota/freshness tests, source cursors, and hosted backfill
  dry runs.
- Risk if skipped: ingestion will fail under source outages, duplicate work, and
  large backfills.
- Deferrable shortcut: local scheduled command and cached fixtures.

## 7. CI/CD And Version Control

- Current choice or missing decision: local tests, retrieval gate report, eval
  gate report, faithfulness gate report, release readiness report, portfolio
  bundle smoke, workbench smoke, non-default runtime workbench smoke, GitHub
  Actions validation workflow, local backfill smoke, and local CI workflow
  guard.
- Production target: GitHub Actions running unit tests, lint/type checks,
  package build, eval regression suite, dependency scanning, and docs checks.
- Validation or test needed: local CI workflow guard is implemented; next prove
  the workflow green on GitHub PR/push, add a failing eval gate demonstration,
  and configure branch protection.
- Risk if skipped: model/retrieval regressions will be invisible.
- Deferrable shortcut: run the same `make validate` path locally until the repo
  is pushed and branch protection is configured.

## 8. Security And RLS

- Current choice or missing decision: credential-free local demo, public-data
  boundaries, allowlisted secret-like scan, explicit external action gates,
  input validation, workbench HTML escaping, local audit-event trail, and
  security threat model are in place; auth, RLS, hosted audit sink, dependency
  scanning, and secret rotation are deferred.
- Production target: threat model, dependency scanning, input sanitization,
  audit logs, row-level or tenant isolation if multi-tenant, least-privilege
  service accounts, and secret rotation.
- Validation or test needed: local security posture report, secret-like scan,
  security posture guard, audit-event tests, and audit drill are implemented;
  next add permission tests, dependency scan, hosted audit-sink tests, and RLS
  tests when hosted auth/data exists.
- Risk if skipped: later hosted versions could leak investigation history,
  source payloads, or API keys.
- Deferrable shortcut: keep the local portfolio demo public-data-only,
  credential-free, and explicit about deferred hosted security controls.

## 9. Rate Limiting

- Current choice or missing decision: in-memory fixed-window limits for
  `POST /query` and `GET /evals/latest`, plus source fetch budget/backoff
  decisions for CPSC, openFDA, and NHTSA; no auth-aware user, tenant, paid-tier,
  or persistent distributed quotas yet.
- Production target: per-user and per-endpoint rate limits, source fetch quotas,
  embedding/model budget limits, exponential backoff, and expensive-query
  protection.
- Validation or test needed: local per-client endpoint rate-limit tests and
  source budget/backoff tests are implemented; next add auth-aware user/tenant
  quota tests, persistent ingestion quota tests, and model budget ceiling tests.
- Risk if skipped: model cost spikes and source API abuse.
- Deferrable shortcut: local in-memory limiters are enough for portfolio
  behavior; keep live fetches out of CI and defer Redis/gateway/shared-worker
  limits until hosting/auth.

## 10. Caching And CDN

- Current choice or missing decision: local sample data, source-shaped fixtures
  in `data/fixtures`, dry-run public API fetch planner, and source budget
  decision output, plus source freshness checks over cached fixtures; live API
  cache writes require explicit `--allow-network`.
- Production target: raw source response cache, embedding cache, query-result
  cache for public data, CDN for static assets, and safe invalidation keyed by
  source timestamp.
- Validation or test needed: dry-run fetch, budget/backoff, and stale-source
  tests are implemented; next add approved live fixture fetch validation, cache
  hit/miss tests, persistent freshness tests, and private-data boundary tests.
- Risk if skipped: repeated model/source calls become slow and expensive.
- Deferrable shortcut: fixture-based source cache in `data/sample` and
  `data/fixtures`.

## 11. Load Balancing And Scaling

- Current choice or missing decision: single local process plus a
  dependency-free local performance budget for deterministic query workflow
  p50, p95, mean latency, success rate, and failing benchmark cases; local
  backfill validates retry idempotency but does not yet benchmark concurrent
  worker throughput.
- Production target: stateless API replicas, worker autoscaling based on queue
  depth, Postgres connection pooling, retrieval index tuning, and graceful
  degradation when model providers are down.
- Validation or test needed: local query performance budget and smoke guard are
  implemented; next add load tests for query concurrency, ingestion backfill,
  queue depth, and hosted API p95 latency.
- Risk if skipped: system cannot handle batch ingestion or analyst bursts.
- Deferrable shortcut: keep the local budget as the CI-safe baseline until a
  hosted or Docker-backed runtime exists.

## 12. Load Tracking And Logs

- Current choice or missing decision: agent trace returned in `RiskBrief`, plus
  dependency-free trace envelopes, JSONL span export, retrieval gate reports,
  eval gate reports, citation faithfulness reports, source readiness reports,
  local performance reports, local audit-event trail, and aggregate release
  readiness reports.
- Production target: structured logs, trace IDs, OpenTelemetry spans, LLM/model
  cost telemetry, source freshness metrics, eval dashboards, slow query logs,
  and incident evidence.
- Validation or test needed: local trace/retrieval/eval/faithfulness export,
  source readiness tests, readiness aggregation tests, performance-budget tests,
  audit-event tests, and audit drill are implemented; next add trace propagation
  tests, hosted log schema tests, alert tests, and eval-dashboard export tests
  after an observability backend is chosen.
- Risk if skipped: failures become impossible to debug and model quality cannot
  be managed.
- Deferrable shortcut: keep deterministic agent trace plus local JSON/JSONL
  artifacts until OpenTelemetry/LangSmith/Ragas integrations are approved.

## 13. Availability And Recovery

- Current choice or missing decision: local liveness/readiness separation is in
  place; current cached source fixtures are ready for all configured sources and
  tests still cover stale, missing, and degraded fixture states; local recovery
  drill validates backup snapshot, restore completeness, and restored query use.
- Production target: health checks, SLOs for query latency and freshness,
  backups, restore drills, source outage runbook, model-provider fallback, and
  export path for customer data.
- Validation or test needed: process health, source freshness, all-source
  fixture coverage, stale fixture, missing fixture, degraded fixture tests, and
  local backup/restore drill are implemented; next add hosted backup restore
  drill, dependency outage simulation, and hosted alert tests.
- Risk if skipped: production credibility is weak and outages cause silent data
  staleness.
- Deferrable shortcut: document failure modes and avoid hosted claims.

## Prioritized Build Sequence

### Now

- Keep the stdlib local demo green.
- Implement data models, sample ingestion, source-shaped fixtures, retrieval,
  agent workflow, local API, durable SQLite storage, optional Postgres adapter,
  static migration validation, dry-run fixture fetch planning, optional FastAPI
  adapter, optional LangGraph graph adapter, local trace export, retrieval
  gate reports, eval gate reports, citation faithfulness reports, release
  readiness reporting, portfolio bundle generator, generated static workbench,
  API-backed local workbench route, local API rate limiting, source fetch
  budget/backoff, all-source fixture coverage, source freshness/degraded-mode
  readiness, browser-verified workbench runtime path, security posture report
  and threat model, local performance budget reporting, local recovery drill,
  local audit-event trail, local idempotent backfill drill, dependency-free CI
  validation workflow, and evals.
- Document the architecture, learning path, and production target.

### Next

- After explicit approval, install optional API dependencies and run FastAPI
  runtime smoke tests.
- After explicit approval, install optional agent dependencies and run LangGraph
  runtime smoke tests.
- Add a production Next.js workbench after frontend dependency approval.
- Expand browser verification into project-owned Playwright tests after
  frontend dependency approval.
- Extend the Docker pgvector parity target with embeddings, vector-similarity
  checks, and index explain checks after model/provider dependencies are
  approved.
- After explicit approval, run bounded live fetch commands that write cached
  source fixtures.
- Add persistent source freshness/quota state once workers or Redis exist.
- Add API concurrency and ingestion backfill benchmarks once a hosted or
  Docker-backed runtime exists.
- Push to GitHub and verify the validation workflow in GitHub Actions when
  remote-state changes are explicitly approved.
- Add a production workbench UI that consumes the same service and artifacts.
- After explicit approval, map local trace/eval artifacts to OpenTelemetry,
  LangSmith, Ragas, or DeepEval.

### Later

- Add visual document retrieval for PDFs/images.
- Add entity graph and graph ML risk features.
- Add forecasting over recall/event time series.
- Add cloud deployment and CI/CD.

### Do Not Build Yet

- Live external alerting.
- Paid-model-only features.
- Multi-tenant auth.
- Production deploys.
- Claims of official recall completeness.
