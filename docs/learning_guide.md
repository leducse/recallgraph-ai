# Learning Guide: What RecallGraph AI Is Teaching

This project is designed so Scott can explain both the product and the
engineering decisions in an interview.

## The One-Sentence Pitch

RecallGraph AI is a product-safety intelligence system that uses RAG,
multi-agent orchestration, and evaluation gates to turn public recall data into
cited risk briefs.

## RAG In This Project

Retrieval-augmented generation means the system does not answer from model
memory alone. It first retrieves evidence, then writes an answer grounded in
that evidence.

Current local version:

```text
question
  -> tokenize and plan
  -> retrieve matching evidence chunks
  -> verify evidence
  -> write cited answer
```

Production version:

```text
question
  -> query understanding
  -> metadata filters
  -> keyword + vector retrieval
  -> reranking
  -> citation verifier
  -> model-written answer with evidence constraints
```

How to speak to it:

- "I separated retrieval from generation so I can measure retrieval quality
  independently."
- "The answer object carries citations and agent traces, which makes quality
  failures debuggable."
- "The local index is intentionally simple, but the chunk and metadata model is
  shaped for pgvector."

## Multi-Agent Orchestration

The first version uses deterministic Python classes that act like agent nodes:

- PlannerAgent: interprets the question and extracts risk dimensions.
- RetrievalAgent: finds the best evidence chunks.
- EvidenceVerifier: filters out weak or unsupported evidence.
- RiskScorer: assigns severity and confidence.
- ReportWriter: writes the final cited brief.

Why start deterministic:

- Stable tests.
- Easier debugging.
- Clear baseline before LLM behavior adds variance.
- Same interface can later be implemented with LangGraph.

How to speak to it:

- "I treated agent orchestration as stateful workflow engineering, not prompt
  chaining."
- "Each node has a narrow responsibility and emits trace metadata."
- "That trace becomes the start of LLMOps observability."

Phase 6 adds a LangGraph-ready adapter without making LangGraph mandatory. The
adapter exposes the node sequence and edges as a contract:

```text
planner
  -> retrieval_agent
  -> evidence_verifier
  -> risk_scorer
  -> report_writer
```

How to speak to it:

- "I kept the deterministic workflow as the baseline and wrapped it with an
  optional LangGraph adapter."
- "That lets me prove the orchestration boundary before I add model-provider
  variance."
- "The graph contract is testable without installing the orchestration runtime."

## LLM Evaluation

The eval harness tests whether the system found the right facts and cited enough
evidence. The local metrics are simple by design:

- expected term coverage
- expected source coverage
- citation count
- pass/fail by case

Production eval additions:

- recall@k and MRR for retrieval
- context precision
- citation accuracy
- faithfulness
- answer relevance
- severity classification F1
- p95 latency and cost per query

How to speak to it:

- "I built evals before adding LLM calls so the model layer has a regression
  harness from day one."
- "I distinguish retrieval failures from generation failures."
- "CI should fail if citation coverage or faithfulness regresses."

## LLMOps

LLMOps is the operational layer for model-backed applications.

In this project, LLMOps means:

- trace every query
- log which evidence was retrieved
- measure quality with offline evals
- track latency and cost
- detect source freshness failures
- keep deterministic fallbacks
- avoid unsupported claims

The current local trace is returned in the `RiskBrief`. Phase 7 also exports it
as a deterministic trace envelope and JSONL span stream. This is not full
production observability yet, but it gives the system a portable artifact that
can later map to OpenTelemetry spans and LangSmith/Ragas/DeepEval style reports.

The eval harness also exports an eval gate report:

- `all_cases_pass`
- `mean_expected_term_coverage`
- `mean_source_coverage`

How to speak to it:

- "I made traces and eval gates concrete before choosing an observability
  vendor."
- "The JSONL span export gives me a portable boundary for OpenTelemetry later."
- "The eval report is CI-ready because it has an explicit pass/fail gate."

## Durable Storage

The project now has a local SQLite repository and a target Postgres/pgvector
schema. That separation is intentional:

- SQLite keeps the solo-engineer demo easy to run.
- Postgres stores production records, source history, evals, and traces.
- pgvector supports embedding search.
- JSONB keeps source-specific fields without forcing every agency into the same
  brittle schema.

How to speak to it:

- "I designed the data model around the RAG debugging path: raw payload,
  normalized record, evidence chunk, agent run, and eval result."
- "The local repository lets me test storage behavior without Docker or cloud
  dependencies."
- "The pgvector migration shows the production path for hybrid keyword and
  vector retrieval."

## Recovery Drill

Phase 23 adds a local recovery drill:

- seed the local SQLite store from cached public fixtures
- export every persisted table to a JSON snapshot
- restore the snapshot into a fresh SQLite database
- compare source and restored stats
- run a cited RAG query from the restored chunks

How to speak to it:

- "I treated backup and restore as an executable quality gate, not a doc-only
  claim."
- "The drill proves that records, chunks, raw source payloads, and an agent run
  survive export and restore."
- "The restored database has to answer a cited query, so the check validates
  application usability, not just table counts."
- "Hosted Postgres backups, retention, RTO/RPO, and DR runbooks are still
  deferred production controls."

## Audit Trail

Phase 24 adds a local audit-event trail:

- API health checks
- API query responses
- latest eval reads
- readiness report generation
- recovery drill completion

The audit trail is different from the agent trace. The trace explains internal
workflow behavior. The audit trail explains actor, action, resource, outcome,
and request ID for incident review.

How to speak to it:

- "I separated workflow traces from audit events because they answer different
  operational questions."
- "The audit drill validates event coverage, schema shape, terminal outcomes,
  and redaction boundaries."
- "Audit metadata intentionally avoids raw prompts, answers, request bodies,
  tokens, and secrets."
- "Hosted audit storage, retention, and access controls are still deferred
  production controls."

## Pgvector Parity

Phase 21 validates the production retrieval path in Docker without changing the
default dependency-free demo.

What it checks:

- local Postgres starts from `docker-compose.yml`
- pgvector extension exists
- `embedding` is a `vector` column
- `text_search` is a `tsvector` column
- sample records and chunks can be seeded
- the labeled retrieval cases pass against SQL ranking

How to speak to it:

- "I did not just draw a pgvector box in the architecture. I added a live parity
  check that seeds the same records into Postgres and runs the retrieval eval
  cases against SQL ranking."
- "The first Docker run exposed a query-semantics mismatch: strict
  `plainto_tsquery` failed one case because the query had extra analyst context
  terms. I fixed it by matching the local token-overlap behavior with an
  OR-shaped `to_tsquery`."
- "The target is explicit because Docker is an external dependency; default CI
  stays fast, but the production path is still testable."

## CI/CD Quality Gates

Phase 8 adds a GitHub Actions workflow that runs the same `make validate`
command used locally. The important design decision is that CI uses the
dependency-free path first:

- unit tests
- demo query
- eval suite
- eval gate report
- trace export
- API contract tests
- LangGraph contract smoke
- storage and fixture smoke tests
- public API fetch dry-run
- static migration check
- CI workflow guard

How to speak to it:

- "I made the local and CI validation paths the same so portfolio reviewers can
  reproduce the quality gate."
- "The workflow guard prevents accidental live fetches, secrets, Docker live
  migration, optional dependency installs, or deploy steps from sneaking into
  the baseline CI."
- "Optional runtime jobs can be added later, but they should be explicit and
  separately gated."

## Rate Limiting

Phase 11 adds local rate limiting for expensive API paths:

- `POST /query`
- `GET /evals/latest`

How to speak to it:

- "I put rate limiting in the shared service layer so the stdlib server and
  optional FastAPI wrapper inherit the same behavior."
- "The local limiter is intentionally in-memory because this phase is still
  laptop-reproducible and dependency-free."
- "The production path is to move the policy to Redis, an API gateway, or a
  provider-native rate limiter once auth and hosting exist."

Phase 12 extends the same idea to public source fetching. Dry-run fetch plans
now show whether a request is allowed by the local source budget before any
network call is made.

How to speak to it:

- "Source APIs need separate controls from user query endpoints because
  ingestion jobs can create bursty backfills."
- "The local budget tracks requested result units, daily budget, and minimum
  interval backoff."
- "The production path is to persist quota state in a worker store or Redis once
  ingestion runs outside a single process."

## Source Freshness And Degraded Mode

Phase 13 adds local source availability checks. The system now inspects cached
fixtures for each configured public source and reports:

- `ready`: cached records are available.
- `stale`: cached records exist but are older than the freshness window.
- `missing`: no cached fixture exists for that source.
- `degraded`: fixture parsing or normalization failed.

How to speak to it:

- "I separated liveness from readiness: the API process can be up while source
  dependencies are degraded."
- "The local version uses fixture modification time as a stand-in for
  ingestion success time; production workers would persist freshness state in
  Postgres or Redis."
- "This is the start of an outage runbook: stale or missing sources become
  visible to the API, CLI, tests, and eventually alerts."
- "I added cached fixtures for every configured local source, so the readiness
  report can pass source health without making live API calls."

## API-Backed Workbench

Phase 14 adds a dependency-free `/workbench` route served by the local API. The
page calls the same contracts a production frontend would use:

- `/health`
- `/sources`
- `/evals/latest`
- `/query`

How to speak to it:

- "I separated the product surface from the generated portfolio artifact: the
  served workbench exercises the real API, while `outputs/workbench.html` is a
  review bundle file."
- "I kept this dependency-free so the project remains reproducible before
  adding a Next.js stack."
- "The next frontend step is mostly presentation, routing, client state, and
  browser testing because the backend contracts are already exercised."

Phase 15 verifies the workbench at runtime through a local server and browser:

- `/workbench` loads.
- `/health`, `/sources`, `/evals/latest`, and `/query` return 200.
- The default cited brief is visible.
- A changed query updates the visible answer.
- The mobile viewport stacks controls cleanly.
- Console checks show no warnings or errors in the verified path.

How to speak to it:

- "I separated CI-safe validation from localhost runtime verification because
  server binding is an environment capability."
- "The runtime smoke script checks the same endpoints the browser uses, while
  Playwright verifies the user-observable path."

## Security Posture

Phase 16 adds a local security posture report and threat model. The important
decision is honesty: the project is a credential-free public-data portfolio
demo, not a production-secure hosted product.

Current controls:

- Public-data-only data boundaries.
- Explicitly prohibited private and credential-bearing data.
- Allowlisted secret-like scan over source, scripts, docs, config, and workflow
  files.
- Explicit gates for live fetches, Docker, optional installs, server binding,
  deploys, and remote pushes.
- Query validation, source-filter validation, top-k bounds, and workbench HTML
  escaping.

How to speak to it:

- "I did not bolt on fake auth. I first documented data classification and the
  exact boundary of what this local demo is allowed to handle."
- "The report marks production readiness as false because hosted auth, RLS,
  hosted audit storage, dependency scanning, and secret rotation are still
  deferred."
- "This demonstrates security judgment: define the boundary, validate the
  boundary, and avoid claiming controls that do not exist yet."

## Performance Budget

Phase 17 adds a local performance budget for the deterministic query workflow.
The goal is not to claim production scale. The goal is to create a repeatable
baseline before the project adds hosted APIs, vector databases, workers, model
providers, and observability vendors.

Current metrics:

- p50 latency
- p95 latency
- mean latency
- max latency
- success rate
- failing benchmark cases

How to speak to it:

- "I treated latency as an LLMOps signal, not as an afterthought."
- "The local benchmark is CI-safe and dependency-free, so it catches accidental
  slowdowns before external model or database variance enters the system."
- "The production version would extend the same idea to API concurrency,
  ingestion backfills, queue depth, model latency, and cost budgets."

## Citation Faithfulness Evaluation

Phase 18 adds a local faithfulness gate. The earlier eval harness asks whether
the answer retrieved expected terms and sources. Faithfulness asks a different
question: did the final answer stay tied to the citations and agent trace?

Current checks:

- unsupported controlled risk terms
- known source mentions that are not present in citations
- citation records missing from agent trace evidence IDs

How to speak to it:

- "I separated retrieval correctness from answer faithfulness because both can
  fail independently."
- "The gate catches hallucination-like drift before I replace the deterministic
  writer with an LLM."
- "The production version would add claim extraction, evidence-span alignment,
  and model-judge scoring with deterministic fallbacks."

## Retrieval Quality Evaluation

Phase 19 adds a local retrieval quality gate. This runs before answer
generation. It asks whether the expected source record appears in the retrieved
results and whether it ranks first for the labeled sample queries.

Current metrics:

- recall@k
- mean reciprocal rank
- first relevant rank
- missed expected records

How to speak to it:

- "I separated retrieval quality from answer quality because a RAG system can
  fail before the LLM ever sees the right evidence."
- "The retrieval report tells me whether the index ranked the expected record,
  while the answer eval and faithfulness gate inspect what happened after
  retrieval."
- "The production version would expand this into source-specific recall@k, MRR
  by risk category, vector similarity parity, embedding comparisons, and reranker
  regression tests."

## Release Readiness

Phase 20 adds an aggregate readiness report. This is the operator-facing view:
it combines the individual gates into a single local release decision.

Current required gates:

- retrieval quality
- answer quality
- citation faithfulness
- performance budget
- local security boundary

How to speak to it:

- "I separated local demo readiness from production readiness."
- "The demo can be ready for review while still honestly saying hosted auth,
  RLS, hosted audit storage, and external observability are deferred."
- "This is the release-manager view: which gates block the local demo, which
  warnings limit interpretation, and which controls are future production work."

## Portfolio Review Bundle

Phase 9 adds a local bundle generator:

```bash
PYTHONPATH=src python3 -m recallgraph_ai portfolio-bundle --output-dir outputs/portfolio_review
```

It writes:

- `risk_brief.json`
- `readiness_report.json`
- `retrieval_report.json`
- `eval_summary.json`
- `eval_report.json`
- `faithfulness_report.json`
- `trace_envelope.json`
- `trace_spans.jsonl`
- `agent_graph.json`
- `sources.json`
- `portfolio_summary.md`
- `manifest.json`
- `workbench.html`

How to speak to it:

- "I made the demo reproducible as files, not just terminal output."
- "The bundle shows the answer, evidence, readiness gate, retrieval gate, eval
  gate, faithfulness gate, trace, graph contract, and source configuration in
  one reviewable package."
- "The generated Markdown summary is the interview talk track, while the JSON
  files are the engineering evidence behind it."
- "The static workbench is a review artifact that lets someone inspect the
  system without running a server; it is not the final production UI."

## Why The Domain Is Strong

Product-safety data is messy in exactly the way real AI systems are messy:

- PDFs and scanned documents
- tables
- product images
- inconsistent agency schemas
- company/entity ambiguity
- changing source freshness
- high cost of hallucinated answers

This makes the project stronger than a generic chat-with-docs demo.

## Interview Story

Use this structure:

1. "I chose product-safety intelligence because public data is messy,
   multimodal, and operationally meaningful."
2. "I built a local-first architecture with source adapters, normalized records,
   chunking, retrieval, agents, and evals."
3. "I avoided a thin API wrapper by adding evidence verification, risk scoring,
   and an eval harness."
4. "The production path is clear: pgvector parity, recovery drills, audit
   trails, optional LangGraph runtime, FastAPI, queues, object storage,
   observability, and CI eval gates."
5. "The main engineering lesson is making unreliable model behavior measurable,
   traceable, and bounded."
