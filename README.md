# RecallGraph AI

**Status:** Phase 25 local scaffold built. No credentials, cloud resources, or
paid model APIs are required for the current demo.

RecallGraph AI is a multimodal product-safety intelligence platform. It ingests
public recall and enforcement records, retrieves grounded evidence, runs a
multi-agent risk workflow, and evaluates whether generated briefs are cited,
faithful, and useful.

The portfolio target is a production-style AI engineering system, not a chatbot:
RAG, source adapters, agent orchestration, evaluation gates, observability, and a
clear path to pgvector, LangGraph, queues, object storage, and LLM monitoring.

## Architecture

![RecallGraph AI architecture](docs/architecture/recallgraph_ai_architecture.svg)

The diagram source is available at
[`docs/architecture/recallgraph_ai_architecture.mmd`](docs/architecture/recallgraph_ai_architecture.mmd)
and was generated through the draw.io diagram MCP for the GitHub package.

## What It Does

Given a question such as:

```text
Which recalled products show fire or burn risk, and what evidence supports that?
```

the local workflow:

1. Loads sample recall/enforcement records shaped like real public API payloads.
2. Chunks each record into evidence.
3. Indexes the evidence in an in-memory hybrid retrieval index.
4. Runs a deterministic multi-agent workflow:
   - planner
   - retrieval agent
   - evidence verifier
   - risk scorer
   - report writer
5. Produces a cited risk brief and an agent trace.
6. Runs retrieval, answer-quality, citation-faithfulness, performance, security,
   audit, recovery, and readiness gates over curated local evidence.

## Why This Is Portfolio-Worthy

RecallGraph AI maps directly to senior AI engineering work:

- Retrieval-augmented generation over messy public data.
- Multi-agent orchestration with state, traces, and deterministic fallbacks.
- LLM evaluation concepts before model calls are added.
- LLMOps-ready telemetry and quality gates.
- Practical data engineering: source adapters, normalization, chunking, metadata,
  and repeatable local validation.
- A credible production path: Postgres/pgvector, object storage, queues,
  workers, LangGraph, FastAPI, OpenTelemetry, and CI eval gates.

## Hugging Face Tasks Represented

The project is designed around the AI task families shown in the reference
screenshots:

- Document Question Answering
- Visual Document Retrieval
- Table Question Answering
- Text Classification
- Zero-Shot Classification
- Sentence Similarity
- Text Ranking
- Summarization
- Image-to-Text
- Image Classification
- Time Series Forecasting
- Graph Machine Learning

The local code currently implements the text/RAG/evaluation path. The
production roadmap documents how visual retrieval, tables, forecasting, and
graph ML fit into the next slices.

## Quickstart

```bash
cd /Users/scottleduc/Projects/portfolio/recallgraph-ai
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m recallgraph_ai demo
python -m recallgraph_ai eval
python -m recallgraph_ai serve
python -m recallgraph_ai fixture-demo
python -m unittest discover -s tests
```

The current package has no third-party runtime dependencies. That is deliberate:
the first slice teaches the architecture and validation loop before introducing
model/provider complexity.

Without installing the package, run the same local loop through `make`:

```bash
make validate
# after Docker approval/open Docker Desktop:
make pgvector-parity
```

## GitHub Package

This repository is ready to publish as a standalone portfolio repo once a
GitHub remote is created. The default public path should remain credential-free
and dependency-light:

```bash
make validate
git init
git add .
git commit -m "Package RecallGraph AI portfolio project"
```

See [`docs/github_publish_checklist.md`](docs/github_publish_checklist.md) for
the full publish checklist, public-claim boundaries, and suggested GitHub repo
metadata.

## Example Output

```text
Question: Which recalled products show fire or burn risk?
Severity: high
Confidence: 0.74
Answer: The strongest matched risk is the DemoPower portable power bank recall...
Citations:
- CPSC DEMO-CPSC-1001: DemoPower Portable Power Banks Recalled...
Trace:
- planner: identified fire/burn risk dimensions
- retrieval_agent: selected top evidence chunks
- evidence_verifier: retained grounded citations
- risk_scorer: high severity because fire/burn/injury signals were present
```

## Source Layout

```text
src/recallgraph_ai/
  agents/        deterministic workflow and optional LangGraph graph adapter
  ingestion/     source adapter contracts, fetch plans, backfill drill, and sample ingestion
  retrieval/     in-memory hybrid retrieval and text ranking
  storage/       local durable repository mirroring the production schema
  evaluation/    offline retrieval, answer, and faithfulness quality gates
  ops/           trace, eval, audit, portfolio, availability, and performance artifacts
  api/           local JSON API service, workbench route, and optional FastAPI adapter
scripts/         local validation helpers
data/sample/     local sample records and eval cases
data/fixtures/   source-shaped CPSC/openFDA/NHTSA payload fixtures
db/migrations/   Postgres/pgvector production schema
docs/            production stack, learning guide, contracts, implementation log
tests/           unit tests for ingestion, retrieval, agents, and evals
```

## Documents

| File | Purpose |
|------|---------|
| [`project_context.md`](project_context.md) | Durable pickup point for future agents and humans. |
| [`docs/portfolio_package.md`](docs/portfolio_package.md) | Executive portfolio package, evidence map, JD mapping, and verified metrics. |
| [`docs/demo_script.md`](docs/demo_script.md) | Five-, ten-, and twenty-minute demo paths with exact commands and talking points. |
| [`docs/reviewer_checklist.md`](docs/reviewer_checklist.md) | Reviewer checklist for validating the project quickly and fairly. |
| [`docs/github_publish_checklist.md`](docs/github_publish_checklist.md) | GitHub packaging checklist, public-claim boundaries, and publish commands. |
| [`SECURITY.md`](SECURITY.md) | Local security boundary and deferred hosted security controls. |
| [`docs/production_stack_design.md`](docs/production_stack_design.md) | Production-stack checklist requested for this build. |
| [`docs/learning_guide.md`](docs/learning_guide.md) | Explanation of the AI engineering concepts being built. |
| [`docs/api_contracts.md`](docs/api_contracts.md) | Current and target API contracts. |
| [`docs/security_threat_model.md`](docs/security_threat_model.md) | Data boundaries, current controls, threats, and deferred production controls. |
| [`docs/release_readiness.md`](docs/release_readiness.md) | Aggregate local-demo readiness and deferred production gaps. |
| [`docs/recovery_drill.md`](docs/recovery_drill.md) | Local backup/export/restore drill and recovery target. |
| [`docs/audit_trail.md`](docs/audit_trail.md) | Local audit-event trail and hosted audit-sink target. |
| [`docs/backfill_drill.md`](docs/backfill_drill.md) | Local idempotent fixture backfill and worker target. |
| [`docs/pgvector_parity.md`](docs/pgvector_parity.md) | Docker-backed Postgres/pgvector retrieval parity gate. |
| [`docs/performance_budget.md`](docs/performance_budget.md) | Local query latency budget and scaling baseline. |
| [`docs/retrieval_eval.md`](docs/retrieval_eval.md) | Retrieval recall/MRR gate over labeled sample records. |
| [`docs/faithfulness_eval.md`](docs/faithfulness_eval.md) | Citation faithfulness gate and hallucination-control baseline. |
| [`docs/storage_design.md`](docs/storage_design.md) | Local SQLite and target Postgres/pgvector storage design. |
| [`docs/phase3_goal.md`](docs/phase3_goal.md) | Bounded Phase 3 goal and external dependency gate. |
| [`docs/phase4_goal.md`](docs/phase4_goal.md) | Bounded Phase 4 goal and public API fixture-fetch gate. |
| [`docs/phase5_goal.md`](docs/phase5_goal.md) | Bounded Phase 5 goal and FastAPI dependency gate. |
| [`docs/phase6_goal.md`](docs/phase6_goal.md) | Bounded Phase 6 goal and LangGraph dependency gate. |
| [`docs/phase7_goal.md`](docs/phase7_goal.md) | Bounded Phase 7 goal and LLMOps export gate. |
| [`docs/phase8_goal.md`](docs/phase8_goal.md) | Bounded Phase 8 goal and CI validation gate. |
| [`docs/phase9_goal.md`](docs/phase9_goal.md) | Bounded Phase 9 goal and portfolio bundle gate. |
| [`docs/phase10_goal.md`](docs/phase10_goal.md) | Bounded Phase 10 goal and static workbench gate. |
| [`docs/phase11_goal.md`](docs/phase11_goal.md) | Bounded Phase 11 goal and API rate-limit gate. |
| [`docs/phase12_goal.md`](docs/phase12_goal.md) | Bounded Phase 12 goal and source fetch budget gate. |
| [`docs/phase13_goal.md`](docs/phase13_goal.md) | Bounded Phase 13 goal and source freshness gate. |
| [`docs/phase14_goal.md`](docs/phase14_goal.md) | Bounded Phase 14 goal and API-backed workbench gate. |
| [`docs/phase15_goal.md`](docs/phase15_goal.md) | Bounded Phase 15 goal and browser runtime verification gate. |
| [`docs/phase16_goal.md`](docs/phase16_goal.md) | Bounded Phase 16 goal and security posture gate. |
| [`docs/phase17_goal.md`](docs/phase17_goal.md) | Bounded Phase 17 goal and performance budget gate. |
| [`docs/phase18_goal.md`](docs/phase18_goal.md) | Bounded Phase 18 goal and citation faithfulness gate. |
| [`docs/phase19_goal.md`](docs/phase19_goal.md) | Bounded Phase 19 goal and retrieval quality gate. |
| [`docs/phase20_goal.md`](docs/phase20_goal.md) | Bounded Phase 20 goal and release readiness gate. |
| [`docs/phase21_goal.md`](docs/phase21_goal.md) | Bounded Phase 21 goal and Docker pgvector parity gate. |
| [`docs/phase22_goal.md`](docs/phase22_goal.md) | Bounded Phase 22 goal and source fixture coverage closure. |
| [`docs/phase23_goal.md`](docs/phase23_goal.md) | Bounded Phase 23 goal and local recovery drill. |
| [`docs/phase24_goal.md`](docs/phase24_goal.md) | Bounded Phase 24 goal and local audit-event trail. |
| [`docs/phase25_goal.md`](docs/phase25_goal.md) | Bounded Phase 25 goal and idempotent local backfill. |
| [`docs/portfolio_positioning.md`](docs/portfolio_positioning.md) | Resume bullets and interview talk track. |
| [`docs/implementation_log.md`](docs/implementation_log.md) | Step-by-step build notes for interview storytelling. |

## Production Roadmap

Now:

- Local data model, source adapters, source-shaped fixtures, retrieval, local
  API, durable SQLite storage, agent workflow, and eval harness.
- Dry-run public API fixture fetch planner for CPSC, openFDA, and NHTSA.
- Optional FastAPI app adapter preserving the existing API service contract.
- Optional LangGraph graph contract and lazy adapter around the existing agent
  nodes.
- Dependency-free LLMOps trace envelopes, JSONL span export, and eval gate
  reports.
- Dependency-free retrieval quality report for recall@k, mean reciprocal rank,
  first relevant rank, and missed expected records.
- Dependency-free release readiness report that aggregates retrieval, answer,
  faithfulness, performance, source-health, and local security gates.
- Dependency-free citation faithfulness report for unsupported risk terms,
  unlinked source mentions, and citation trace coverage.
- GitHub Actions validation workflow and local CI workflow guard.
- Local portfolio review bundle that packages demo, readiness, retrieval, eval,
  faithfulness, trace, graph, source, and interview-summary artifacts.
- Generated static workbench HTML inside the portfolio bundle for review
  without a server.
- Dependency-free `/workbench` route backed by the real local API contracts.
- Browser-verified local workbench path with clean console/network checks,
  visible cited brief, responsive mobile layout, and a non-default runtime
  smoke script.
- Dependency-free security posture report, data boundaries, secret-like scan,
  and threat model for the public-data portfolio demo.
- Dependency-free performance budget with local p50/p95/mean latency,
  success-rate gates, and failing-case reporting.
- Dependency-free API request context and per-client rate limiting for expensive
  local endpoints.
- Dependency-free public source fetch budgets and backoff decisions before live
  fixture fetches.
- Dependency-free source freshness, missing-fixture, and degraded-mode health
  reporting for cached public-source fixtures, with fixture coverage for all
  four configured sources.
- Dependency-free local recovery drill that exports a SQLite snapshot, restores
  it into a fresh database, compares source/restored stats, and verifies a cited
  query on restored chunks.
- Dependency-free local audit-event trail for API query/eval access, readiness
  report generation, and recovery drill completion, with redaction gates.
- Dependency-free idempotent fixture backfill drill that covers all configured
  sources, persists raw payloads, writes ingestion run history, and proves safe
  reruns.
- Deterministic results and tests.
- Postgres/pgvector migration, Docker Compose dev database definition, optional
  Postgres repository adapter, static migration validation, and live Docker
  migration smoke command.
- Docker-backed pgvector retrieval parity target that seeds sample records,
  verifies `vector`/`tsvector` schema, and passes 4 / 4 labeled retrieval cases.
- Documentation that explains production choices and tradeoffs.
- Portfolio package, demo script, and reviewer checklist for recruiter or
  hiring-manager review.

Next:

- Review/polish the portfolio package and decide what to publish publicly.
- Install optional API dependencies and run FastAPI smoke tests after explicit
  approval.
- Install optional agent dependencies and run LangGraph runtime smoke tests
  after explicit approval.
- Production Next.js analyst workbench after explicit frontend dependency
  approval.
- Approved live CPSC/openFDA/NHTSA fixture fetches using `--allow-network`.
- Source outage runbook drills and persistent freshness/quota state after
  workers are introduced.
- API concurrency benchmarks and ingestion backfill benchmarks after a hosted
  or Docker-backed runtime is approved.
- Optional dependency runtime smoke jobs after explicit approval.
- Expand browser checks into project-owned Playwright tests after frontend
  dependency approval.
- Add auth, RLS, dependency scanning, hosted audit sink, and secret management
  before any hosted multi-user version.
- LangSmith, OpenTelemetry, Ragas, DeepEval, or equivalent integrations after
  explicit dependency approval.

Later:

- Visual document retrieval over PDFs/images.
- Entity graph and graph-based risk scoring.
- Forecasting for recall volume by category/company.
- Cloud deployment with queues, workers, object storage, and CI/CD.

Do not build yet:

- Live alerting to external stakeholders.
- Production authentication/tenancy.
- Expensive always-on model calls.
- Any claims of official recall completeness without source-by-source validation.
