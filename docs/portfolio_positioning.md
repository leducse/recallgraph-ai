# Portfolio Positioning

## Project Name

RecallGraph AI

## Short Description

RecallGraph AI is a product-safety intelligence platform that uses RAG,
multi-agent orchestration, and evaluation gates to turn public recall and
enforcement data into cited risk briefs.

## Real-World Problem

Product, retail, insurance, legal, and operations teams need to monitor recall
and enforcement signals across fragmented public sources. The data arrives as
records, PDFs, tables, images, agency text, and inconsistent categories.

RecallGraph AI shows how an AI engineer can build a system that retrieves
evidence, evaluates answer quality, traces agent decisions, and avoids
unsupported claims.

## AI Engineering JD Mapping

This project maps to common senior AI engineering requirements:

- RAG system design over heterogeneous public data.
- Agent orchestration with planner, retriever, verifier, scorer, and writer
  nodes, plus an optional LangGraph adapter contract.
- Retrieval evaluation, LLM evaluation, citation faithfulness checks, and
  regression testing.
- LLMOps patterns: traces, quality gates, latency/cost metrics, source
  freshness, deterministic trace exports, eval gate reports, performance
  budgets, retrieval gates, citation faithfulness gates, audit trails, release
  readiness, and fallbacks.
- Data engineering for ingestion, normalization, chunking, metadata, and source
  freshness.
- Backend engineering for APIs, contracts, jobs, idempotency, and operational
  boundaries, including request metadata, rate limiting, and degraded-mode
  source readiness.
- Production architecture across auth, storage, queues, observability, CI/CD,
  rate limits, and recovery.
- CI/CD quality gates that run tests, retrieval evals, answer evals, trace
  export, contract checks, and migration static validation.
- Portfolio review bundle that packages the demo answer, retrieval gates, eval
  gates, faithfulness gates, readiness gates, traces, agent graph, source
  specs, and interview summary.
- Static workbench artifact for reviewing the system without a server.
- API-backed local workbench route for querying the real service and inspecting
  citations, traces, evals, and source readiness.
- Browser-verified workbench path with clean console/network checks and mobile
  layout inspection.
- Security posture report and threat model that distinguish local public-data
  guardrails from deferred hosted auth, RLS, audit, dependency scan, and secret
  management requirements.

## Resume-Ready Bullets

Use measured metrics only after they are true in the repo. These are target
bullets to work toward:

- Built RecallGraph AI, a multimodal product-safety intelligence platform using
  RAG, multi-agent orchestration, and offline evaluation over public recall and
  enforcement data.
- Implemented source adapters, normalized safety records, hybrid retrieval,
  local durable storage, source-shaped fixture ingestion, evidence
  verification, risk scoring, cited answer generation, trace exports, and an
  eval harness with CI-ready quality gates.
- Added a dependency-free retrieval evaluation report with recall@k, mean
  reciprocal rank, first relevant rank, and missed-record diagnostics over
  labeled sample records.
- Added a Docker-backed pgvector retrieval parity gate that verifies the live
  Postgres schema and passes 4 / 4 labeled retrieval cases against SQL ranking.
- Added a dependency-free release readiness report that aggregates retrieval,
  answer quality, faithfulness, performance, source-health, and local security
  gates while keeping production readiness explicitly false.
- Added a dependency-free citation faithfulness gate that detects unsupported
  controlled risk terms, unlinked source mentions, and citations missing from
  agent trace evidence.
- Added dependency-free CI validation that gates tests, evals, trace export,
  API contracts, storage smoke tests, fetch dry-runs, and migration checks.
- Generated a local portfolio review bundle with cited answer output, readiness
  report, retrieval report, eval gate report, faithfulness report, span-style
  trace export, source specs, graph contract, and interview talk track.
- Added a generated static workbench artifact so reviewers can inspect risk
  brief, eval gates, trace spans, graph contract, source specs, and artifacts
  without installing frontend tooling.
- Added a dependency-free API-backed workbench route that calls the same
  `/health`, `/sources`, `/evals/latest`, and `/query` contracts targeted by a
  future Next.js frontend.
- Verified the workbench at runtime with localhost server checks, browser
  network inspection, console inspection, custom query update, and mobile
  viewport review.
- Added a dependency-free security posture report with public-data boundaries,
  current controls, secret-like scanning, and explicit deferred production
  security requirements.
- Added a dependency-free local performance budget that reports p50, p95, mean,
  max latency, success rate, and failing benchmark cases for the deterministic
  query workflow.
- Added local per-client rate limiting and request IDs for expensive API
  endpoints, with a clear path to Redis or API-gateway limits in production.
- Added public source fetch budgets and backoff checks so live fixture fetching
  has quota controls before real API calls are used.
- Added source freshness and degraded-mode readiness checks for cached public
  source fixtures, separating process liveness from dependency readiness.
- Closed cached fixture coverage for all four configured local sources so the
  source-health readiness gate passes without live API calls.
- Added a dependency-free recovery drill that exports local persisted tables,
  restores them into a fresh SQLite database, and verifies restored RAG query
  usability.
- Added a dependency-free local audit-event trail that records actor, action,
  resource, outcome, and request ID for API query/eval access, readiness report
  generation, and recovery drill completion without raw prompts or answers.
- Added a dependency-free idempotent fixture backfill drill that covers all four
  configured sources, persists raw payloads, records ingestion-run history, and
  proves safe reruns before queue infrastructure is introduced.
- Designed production path for Postgres/pgvector, LangGraph, FastAPI, object
  storage, queued ingestion workers, OpenTelemetry traces, and LLM evaluation
  dashboards.
- Created a deterministic local baseline that passes 100% of curated sample
  retrieval, answer-eval, and faithfulness cases before adding model-provider
  variance.

Future measured bullets:

- Indexed `N` public records across CPSC, openFDA, NHTSA, and USDA sources.
- Achieved `X%` citation coverage and `Y%` expected-term coverage across `N`
  curated product-safety QA cases.
- Passed citation faithfulness gates with 0 unsupported risk terms, 0 unlinked
  source mentions, and 1.0 mean trace coverage on the sample suite.
- Achieved 1.0 mean recall@k and 1.0 mean reciprocal rank across 4 labeled
  sample retrieval cases.
- Passed Docker-backed pgvector retrieval parity with 4 / 4 labeled cases, 4
  seeded records, 8 seeded chunks, and verified `vector`/`tsvector` columns.
- Passed 5/5 required local readiness gates and 0 advisory warnings while
  explicitly marking production readiness false.
- Passed local recovery drill with 4 restored records, 8 restored chunks, 4
  restored raw payloads, 1 exported agent run, and a grounded restored CPSC
  citation.
- Passed local audit drill with 5 required actions, 5 successful events, 0
  missing required actions, and 0 prohibited metadata keys.
- Passed local backfill drill with 4 records, 8 chunks, 4 raw payloads across
  two idempotent runs, 4 / 4 configured source coverage, and 2 ingestion-run
  history rows.
- Reduced manual recall research workflow from `X` minutes to `Y` minutes in a
  reproducible demo.
- Held p95 local query latency below 1 ms in recent 15-iteration local
  deterministic benchmark runs, under the configured 250 ms budget.

## Interview Talk Track

1. "I selected product-safety intelligence because it is public, useful, messy,
   and multimodal."
2. "The local scaffold separates ingestion, retrieval, agent state, report
   writing, and evaluation so each layer can be tested independently."
3. "I started deterministic on purpose, then added a LangGraph-ready adapter so
   the orchestration boundary is clear before adding LLM variance."
4. "I added retrieval evals because a bad RAG answer may start with the index
   failing to rank the right evidence."
5. "The evidence verifier is important: broad retrieval may find related but
   irrelevant records, so cited evidence has to match the planned risk
   dimensions."
6. "I added a separate faithfulness gate so the final answer cannot introduce
   unsupported controlled risk terms or source mentions without failing CI."
7. "The readiness report aggregates the gates and keeps the distinction between
   local demo readiness and production readiness explicit."
8. "The pgvector parity target proves the production retrieval path with a live
   Postgres container while keeping default validation dependency-free."
9. "The recovery drill proves backup artifacts can be restored into a queryable
   store, while hosted DR remains explicitly deferred."
10. "The audit trail separates incident-review evidence from agent traces: who
   did what, to which resource, under which request ID, without logging raw
   prompts or answers."
11. "The backfill drill proves ingestion is safe to retry before adding queue
   infrastructure, worker concurrency, cursors, and dead-letter queues."
12. "The production design covers the full stack, including data storage,
   queues, source freshness, rate limits, trace exports, observability, eval
   gates, and fallback behavior."
13. "The portfolio bundle is the artifact I would hand to a reviewer: it shows
   both the user-facing result and the engineering evidence behind it."
14. "The static workbench is intentionally a review artifact; the served
   workbench is the local product surface; the production target remains a
   Next.js analyst UI backed by the same API."

## Differentiators

- It is not a generic chat-with-PDF app.
- It uses public, operationally meaningful data.
- It combines retrieval, agents, evals, and production design.
- It has a credible local-first path and a clear cloud path.
- It is scoped for a solo engineer to ship in 1 to 3 months.
