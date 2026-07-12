# Project Context: RecallGraph AI

## Purpose And Current Status

RecallGraph AI is a portfolio-grade AI engineering project for product-safety
intelligence. It turns public recall, enforcement, complaint, filing, and news
data into cited risk briefs with an auditable multi-agent workflow and offline
evaluation harness.

Current status: Phase 25 local scaffold. The repo includes data models, sample
records, source-shaped fixtures, source adapter contracts, local hybrid
retrieval, deterministic multi-agent orchestration, a dependency-free JSON API
service with local rate limiting and API-backed workbench route, an optional
FastAPI adapter, an optional LangGraph adapter and graph contract,
dependency-free trace, retrieval-eval, answer-eval, and citation-faithfulness
export artifacts, a SQLite durable repository, a
Postgres repository adapter, Postgres and pgvector migration assets, static and
live migration validation commands, a dry-run public API fixture fetcher with
source budget/backoff controls, dependency-free source freshness and
degraded-mode reporting, an eval harness, tests, a dependency-free CI workflow,
a local portfolio review bundle generator with static workbench output,
browser-verified local workbench runtime path, dependency-free security posture
reporting, dependency-free local performance budget reporting, dependency-free
release readiness reporting, Docker-backed pgvector retrieval parity reporting,
all-source cached fixture coverage, dependency-free local recovery drill
reporting, dependency-free local audit-event trail reporting, dependency-free
idempotent fixture backfill reporting, and production design docs.

Related hosted demo surface: the consulting website now includes a
fixture-backed RecallGraph Analyst Workbench at
`/Users/scottleduc/Projects/consulting-website/app/apps/recallgraph-ai/page.tsx`.
It exposes a risk queue, cited brief, evidence panel, agent trace, eval gates,
review actions, and a deterministic dashboard copilot over the same portfolio
story. It is a public demo surface only; it does not replace the production API,
pgvector, auth, live source ingestion, or LLM-provider path.

Project mode: portfolio with productionization patterns. Optimize for recruiter
clarity, senior AI engineering credibility, reproducible demos, and clear
explanations that Scott can use in interviews.

## Architecture Map

```text
Public data sources
  -> source adapters
  -> normalized RecallRecord objects
  -> chunking and metadata enrichment
  -> hybrid retrieval index
  -> multi-agent risk workflow
  -> cited risk brief
  -> offline retrieval, answer, and faithfulness quality gates
```

Production target:

```text
CPSC/openFDA/NHTSA/USDA/SEC/news
  -> scheduled ingestion workers
  -> object storage for raw artifacts
  -> Postgres operational schema
  -> pgvector hybrid retrieval
  -> entity graph
  -> LangGraph agent workflow
  -> FastAPI service
  -> analyst workbench UI
  -> traces, evals, dashboards, CI gates
```

## Key Logic Map

- `src/recallgraph_ai/models.py`: shared domain models for records, chunks,
  retrieval hits, agent traces, briefs, and eval results.
- `src/recallgraph_ai/ingestion/sources.py`: source adapter contracts and public
  API URL builders for CPSC, openFDA, and NHTSA.
- `src/recallgraph_ai/ingestion/fetcher.py`: bounded public API fetch planner
  explicit `--allow-network` fixture writer, and source fetch budget/backoff
  policy.
- `src/recallgraph_ai/ingestion/fixtures.py`: source-shaped fixture loader that
  normalizes CPSC, openFDA, and NHTSA payload examples.
- `src/recallgraph_ai/ingestion/backfill.py`: dependency-free local fixture
  backfill drill with source coverage checks, idempotent rerun validation, and
  ingestion run history.
- `src/recallgraph_ai/ingestion/pipeline.py`: sample loading and evidence
  chunking.
- `src/recallgraph_ai/retrieval/index.py`: local in-memory hybrid retrieval and
  text ranking.
- `src/recallgraph_ai/storage/sqlite_repo.py`: local durable repository for
  records, chunks, raw payloads, agent runs, eval run history, and ingestion
  run history.
- `src/recallgraph_ai/storage/postgres_repo.py`: optional Postgres repository
  adapter using lazy `psycopg` imports and tested SQL/parameter mapping.
- `src/recallgraph_ai/storage/migration_check.py`: static migration shape
  validator for environments where Docker is unavailable.
- `src/recallgraph_ai/agents/orchestrator.py`: planner, retrieval, evidence
  verification, risk scoring, and report writing.
- `src/recallgraph_ai/agents/langgraph_adapter.py`: optional LangGraph graph
  contract and lazy runtime wrapper around the existing workflow nodes.
- `src/recallgraph_ai/evaluation/harness.py`: offline evaluation over curated
  cases.
- `src/recallgraph_ai/evaluation/retrieval.py`: dependency-free retrieval
  evaluation for recall@k, reciprocal rank, first relevant rank, and missed
  expected records.
- `src/recallgraph_ai/evaluation/faithfulness.py`: dependency-free citation
  faithfulness gate for unsupported risk terms, unlinked source mentions, and
  citation trace coverage.
- `src/recallgraph_ai/ops/telemetry.py`: dependency-free trace envelopes,
  JSONL span export, and eval gate reports for LLMOps readiness.
- `src/recallgraph_ai/ops/availability.py`: dependency-free source freshness,
  missing-fixture, stale-cache, and degraded-mode health reporting.
- `src/recallgraph_ai/ops/performance.py`: dependency-free query benchmark
  cases, p50/p95/mean latency metrics, success-rate gates, and JSON-ready
  performance reports.
- `src/recallgraph_ai/ops/readiness.py`: aggregate local release readiness
  report for retrieval, answer quality, faithfulness, performance, source
  health, local security, and deferred production gaps.
- `src/recallgraph_ai/ops/recovery.py`: dependency-free local backup snapshot,
  restore, stats comparison, and restored-query recovery drill.
- `src/recallgraph_ai/ops/audit.py`: dependency-free local JSONL audit events,
  redaction boundary, audit gates, and audit drill.
- `src/recallgraph_ai/ops/portfolio_bundle.py`: local portfolio bundle
  generator for demo, eval, trace, graph, source, static workbench, and
  interview artifacts.
- `src/recallgraph_ai/api/service.py`: dependency-free local API service for
  `/workbench`, `/health`, `/sources`, `/query`, and `/evals/latest`.
- `src/recallgraph_ai/api/rate_limit.py`: dependency-free fixed-window
  rate-limit policy and in-memory limiter for local API readiness.
- `src/recallgraph_ai/api/workbench.py`: dependency-free analyst workbench HTML
  backed by the real local API contracts.
- `src/recallgraph_ai/api/server.py`: optional local HTTP wrapper for the API
  service.
- `src/recallgraph_ai/api/fastapi_app.py`: optional FastAPI app factory wrapping
  the existing service contract.
- `src/recallgraph_ai/security/policy.py`: dependency-free security posture
  report, data boundaries, current controls, and allowlisted secret-like scan.
- `src/recallgraph_ai/cli.py`: runnable demo and eval commands.
- `.github/workflows/validate.yml`: GitHub Actions workflow for the
  dependency-free `make validate` gate.
- `scripts/validate_ci_workflow.py`: local guard for CI workflow scope.
- `scripts/validate_workbench_runtime.py`: probes an already-running local
  server for `/workbench`, favicon, health, sources, evals, and query behavior.
- `scripts/validate_security_posture.py`: validates the local security posture
  report and allowlisted secret-like scan.
- `scripts/validate_performance_budget.py`: validates the local performance
  budget for deterministic query workflow latency and success rate.
- `scripts/validate_faithfulness_report.py`: validates the citation
  faithfulness report for current sample QA cases.
- `scripts/validate_retrieval_report.py`: validates the retrieval quality
  report for labeled sample retrieval cases.
- `scripts/validate_readiness_report.py`: validates aggregate local demo
  readiness and keeps `production_ready` false.
- `scripts/validate_recovery_drill.py`: validates local backup/export/restore
  behavior and restored RAG usability.
- `scripts/validate_audit_drill.py`: validates local audit-event coverage,
  identity fields, schema shape, terminal outcomes, and redaction boundaries.
- `scripts/validate_backfill_drill.py`: validates all-source fixture backfill,
  idempotent reruns, raw-payload persistence, and ingestion run history.
- `scripts/validate_pgvector_parity.py`: starts/uses the local Docker Compose
  Postgres service, seeds sample records, verifies pgvector/tsvector schema, and
  runs labeled retrieval parity checks.
- `db/migrations/001_init_pgvector.sql`: target Postgres/pgvector schema.
- `docker-compose.yml`: local Postgres/pgvector dev service.
- `scripts/validate_live_migration.sh`: live pgvector migration smoke test,
  intentionally run only after Docker approval.
- `docs/phase21_goal.md`: bounded Phase 21 scope and Docker pgvector parity
  gate.
- `docs/phase22_goal.md`: bounded Phase 22 scope and source fixture coverage
  closure.
- `docs/phase23_goal.md`: bounded Phase 23 scope and local recovery drill.
- `docs/pgvector_parity.md`: live Postgres/pgvector retrieval parity explainer.
- `docs/recovery_drill.md`: local backup/export/restore drill explainer.
- `docs/phase24_goal.md`: bounded Phase 24 scope and local audit-event trail.
- `docs/audit_trail.md`: local audit-event trail and hosted audit-sink target.
- `docs/phase25_goal.md`: bounded Phase 25 scope and idempotent local backfill.
- `docs/backfill_drill.md`: local fixture backfill and production worker target.
- `docs/portfolio_package.md`: executive portfolio package, evidence map,
  senior AI engineering JD mapping, and verified local impact metrics.
- `docs/demo_script.md`: five-, ten-, and twenty-minute demo script with exact
  commands, expected results, approval-gated commands, and interview close.
- `docs/reviewer_checklist.md`: quick reviewer path, evidence checklist, and
  clear claims not made by the local scaffold.
- `docs/phase3_goal.md`: bounded Phase 3 scope and external dependency gate.
- `docs/phase4_goal.md`: bounded Phase 4 scope and public API network gate.
- `docs/phase5_goal.md`: bounded Phase 5 scope and FastAPI dependency gate.
- `docs/phase6_goal.md`: bounded Phase 6 scope and LangGraph dependency gate.
- `docs/phase7_goal.md`: bounded Phase 7 scope and LLMOps export gate.
- `docs/phase8_goal.md`: bounded Phase 8 scope and CI validation gate.
- `docs/phase9_goal.md`: bounded Phase 9 scope and portfolio bundle gate.
- `docs/phase10_goal.md`: bounded Phase 10 scope and static workbench gate.
- `docs/phase11_goal.md`: bounded Phase 11 scope and API rate-limit gate.
- `docs/phase12_goal.md`: bounded Phase 12 scope and source fetch budget gate.
- `docs/phase13_goal.md`: bounded Phase 13 scope and source freshness gate.
- `docs/phase14_goal.md`: bounded Phase 14 scope and API-backed workbench gate.
- `docs/phase15_goal.md`: bounded Phase 15 scope and workbench runtime
  verification gate.
- `docs/phase16_goal.md`: bounded Phase 16 scope and security posture gate.
- `docs/phase17_goal.md`: bounded Phase 17 scope and performance budget gate.
- `docs/phase18_goal.md`: bounded Phase 18 scope and citation faithfulness
  gate.
- `docs/phase19_goal.md`: bounded Phase 19 scope and retrieval quality gate.
- `docs/phase20_goal.md`: bounded Phase 20 scope and release readiness gate.
- `docs/release_readiness.md`: aggregate readiness gate, current advisory status,
  and deferred production gaps.
- `docs/performance_budget.md`: local performance budget, current benchmark
  cases, and production scaling roadmap.
- `docs/retrieval_eval.md`: retrieval quality gate, current recall/MRR checks,
  and production retrieval-eval roadmap.
- `docs/faithfulness_eval.md`: citation faithfulness gate, current checks, and
  production model-judge roadmap.
- `docs/security_threat_model.md`: current data boundaries, controls, threats,
  and deferred hosted security requirements.

## Data Flow And External Dependencies

Local demo data:

```text
data/sample/recalls.json
  -> load_sample_records()
  -> records_to_chunks()
  -> optional SQLiteRecallRepository persistence
  -> InMemoryHybridIndex
  -> RecallGraphWorkflow.ask()
  -> RiskBrief
```

Source-shaped fixture flow:

```text
data/fixtures/{cpsc,openfda_food,nhtsa}/*.json
  -> load_fixture_directory()
  -> source-specific normalizer
  -> SQLiteRecallRepository raw payload + normalized record storage
```

Current external dependency stance:

- No credentials.
- No live API calls during tests.
- No model provider dependency.
- LangGraph is optional and not installed by default.
- Public source adapters are implemented as contracts and URL builders.
- Cached fixtures cover all four configured local sources: CPSC, openFDA food,
  openFDA device, and NHTSA.
- Docker is used only for explicit live migration and pgvector parity targets.

Target real-world data APIs:

- CPSC recall REST API for consumer product recalls.
- openFDA food/device enforcement APIs for recall/enforcement records.
- NHTSA public recall and complaint APIs for vehicle safety signals.
- USDA FSIS recall pages or feeds for food safety notices.
- SEC EDGAR filings for public-company risk context.
- News/GDELT style source for public incident context.

## Validation Commands

```bash
cd /Users/scottleduc/Projects/portfolio/recallgraph-ai
make validate
PYTHONPATH=src python3 -m recallgraph_ai serve --port 8088
# then open http://127.0.0.1:8088/workbench after server approval
PYTHONPATH=src python3 -m recallgraph_ai fixture-demo
PYTHONPATH=src python3 -m recallgraph_ai fetch-fixture --source openfda_food --search 'recalling_firm:"North Valley Foods"' --limit 1
PYTHONPATH=src python3 -m recallgraph_ai agent-graph
PYTHONPATH=src python3 -m recallgraph_ai source-health
PYTHONPATH=src python3 -m recallgraph_ai trace-demo --format jsonl
PYTHONPATH=src python3 -m recallgraph_ai eval-report
PYTHONPATH=src python3 -m recallgraph_ai faithfulness-report
PYTHONPATH=src python3 -m recallgraph_ai retrieval-report
PYTHONPATH=src python3 -m recallgraph_ai readiness-report --project-root .
PYTHONPATH=src python3 -m recallgraph_ai recovery-drill --project-root . --report-path outputs/recovery_report.json
PYTHONPATH=src python3 -m recallgraph_ai audit-drill --project-root . --report-path outputs/audit_report.json
PYTHONPATH=src python3 -m recallgraph_ai backfill-drill --report-path outputs/backfill_report.json
PYTHONPATH=src python3 -m recallgraph_ai perf-report --iterations 5
PYTHONPATH=src python3 -m recallgraph_ai portfolio-bundle --output-dir outputs/portfolio_review
PYTHONPATH=src python3 scripts/validate_migration.py
python3 scripts/validate_ci_workflow.py
python3 scripts/validate_workbench_runtime.py  # requires a running server
PYTHONPATH=src python3 scripts/validate_security_posture.py
PYTHONPATH=src python3 scripts/validate_performance_budget.py
PYTHONPATH=src python3 scripts/validate_faithfulness_report.py
PYTHONPATH=src python3 scripts/validate_retrieval_report.py
PYTHONPATH=src python3 scripts/validate_readiness_report.py
PYTHONPATH=src python3 scripts/validate_recovery_drill.py
PYTHONPATH=src python3 scripts/validate_audit_drill.py
PYTHONPATH=src python3 scripts/validate_backfill_drill.py
make pgvector-parity  # requires Docker approval
```

## Architecture Decisions And Tradeoffs

- Start stdlib-only to keep the first slice reproducible and explainable.
- Use deterministic local agents before introducing LLM calls so evaluation has
  a stable baseline.
- Keep retrieval quality, answer quality, and answer faithfulness separate:
  retrieval evals check expected record ranking, expected-term/source evals
  check answer evidence coverage, and faithfulness gates check whether the final
  answer stays tied to cited evidence and trace state.
- Keep release claims explicit: `local_demo_ready` can be true when required
  local gates pass, while `production_ready` remains false until hosted
  controls exist.
- Use source adapter contracts now, live ingestion later, to avoid brittle tests
  and rate-limit issues.
- Public source fetching is dry-run by default and requires `--allow-network`
  for a live call.
- Use a local SQLite repository now, but keep record/chunk metadata shaped for
  Postgres and pgvector migration; Postgres adapter is optional until Docker or
  a managed database is available.
- Keep pgvector parity explicit and Docker-gated: the live target validates
  schema, seed data, and retrieval ranking, but default CI stays dependency-free.
- Keep FastAPI optional until dependencies are explicitly approved; route
  contracts are testable without installing FastAPI.
- Keep LangGraph optional until dependencies are explicitly approved; the graph
  contract is testable without installing LangGraph.
- Export local trace and eval artifacts before adding observability vendors so
  the project has a portable quality/diagnostic baseline.
- Keep CI dependency-free until optional runtime dependency jobs are explicitly
  approved.
- Generate portfolio bundle artifacts into ignored `outputs/` so review assets
  are reproducible but not committed.
- Treat generated `workbench.html` as a review artifact; the production frontend
  target remains a real workbench app.
- Treat `/workbench` as a dependency-free product surface that proves the API
  contract and workflow ergonomics before adding Next.js.
- Keep localhost runtime smoke separate from `make validate` because this
  sandbox requires explicit approval for server binding and local socket probes.
- Keep security posture honest: the local demo is credential-free and
  public-data-only with a local audit trail, but hosted auth, RLS, hosted audit
  sink, dependency scanning, and secret rotation are deferred requirements.
- Treat performance as an LLMOps signal: local p50/p95/mean latency and
  success-rate budgets are validated now, while distributed load testing and
  hosted dashboards are deferred.
- Use in-memory rate limiting only for local behavior and tests; production
  should move limits to API gateway, Redis, or provider-native infrastructure.
- Use in-memory source fetch budgets only for local behavior and tests;
  production should persist quotas and backoff state in a shared worker store.
- Keep liveness and readiness separate: `/health` can report process liveness
  as ok while source readiness is degraded by stale, missing, or malformed
  cached public-source fixtures.
- Keep fixture coverage honest: local cached fixtures prove adapter/readiness
  shape, not production source completeness.
- Treat recovery as a tested workflow, not a statement of intent: local export
  and restore are validated now, while hosted backups, retention, RTO/RPO, and
  DR runbooks remain future production work.
- Treat audit logging as a redacted evidence trail, not raw observability
  dumping: local JSONL audit events cover query, eval, readiness, and recovery
  actions now, while hosted audit sinks, retention, and access controls remain
  future production work.
- Treat ingestion backfills as retryable jobs, not one-off scripts: local
  fixture backfill proves source coverage, raw payload persistence, idempotent
  reruns, and run history now; queues, DLQs, cursors, and worker concurrency
  remain future production work.
- Treat LLMOps as quality, trace, and cost controls, not as a vendor dashboard
  added at the end.
- Avoid official safety-alert claims. This is an intelligence and triage
  assistant unless a future version is validated source-by-source.

## Known Risks

- Scope creep: multimodal retrieval, graph ML, forecasting, UI, and cloud deploy
  can each become a separate project. Keep the milestone sequence strict.
- Source ambiguity: recall APIs differ in coverage, freshness, and terminology.
  Each connector needs source-specific tests and limitation notes.
- Freshness ambiguity: local fixture modification time is only a stand-in for
  production ingestion success timestamps until a worker store exists.
- Evaluation quality: synthetic evals are useful for CI, but portfolio claims
  should use real sampled records once live ingestion exists.
- Retrieval coverage: the current labeled retrieval suite is intentionally
  small and local; production claims require larger labeled samples by source
  and risk category.
- Hallucination risk: future LLM report writing must be citation-gated and
  evaluated before model output is trusted; current deterministic checks are a
  baseline, not a substitute for claim-level model-judge evals.
- Cloud cost: model calls, embedding jobs, and crawlers need quotas and caching.
- Performance claims: the current budget covers local deterministic queries
  only; hosted API concurrency, ingestion backfills, and model-provider latency
  still need separate tests.

## Next Iterations

1. Review the portfolio package, demo script, and reviewer checklist before
   adding any new production slices.
2. Decide what should be published publicly and what should stay local.
3. After explicit approval, install `.[api]` and run FastAPI smoke tests.
4. After explicit approval, install `.[agents]` and run LangGraph runtime
   smoke tests.
5. After explicit approval, run one live fixture fetch per source with
   `--allow-network` and review normalized results.
6. Add persistent freshness/quota state once ingestion workers exist.
7. Connect the hosted fixture-backed workbench to the RecallGraph API once a
   deployed backend, auth boundary, and cost controls exist.
8. Push to GitHub and observe the validation workflow when Scott is ready.
9. After explicit approval, map local trace/eval artifacts to OpenTelemetry,
   LangSmith, Ragas, or DeepEval.
10. Add hosted API concurrency and ingestion backfill benchmarks after a
    deployed or Docker-backed runtime exists.

## Important Concepts

### Principal Engineer / PhD Level

The core system is a retrieval-and-reasoning pipeline over heterogeneous public
safety data. The hard parts are source normalization, temporal consistency,
entity resolution, retrieval calibration, citation faithfulness, and quality
gating under model uncertainty. The production architecture separates raw
artifact storage, operational records, vector retrieval, graph features, agent
state, eval telemetry, and performance telemetry so each subsystem can be
validated independently.

### 101 Undergraduate Level

The system collects recall records, breaks them into searchable evidence, finds
the most relevant facts for a question, and writes a short answer with citations.
Different agents handle planning, retrieval, checking evidence, scoring risk,
and writing. Tests check whether the answer used the right evidence and whether
the local workflow stays under a latency budget.

### Brief Non-Technical Explanation

RecallGraph AI helps teams quickly understand product-safety risk by searching
public recall information and producing cited summaries that show where each
claim came from.
