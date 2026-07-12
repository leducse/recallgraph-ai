# Portfolio Package: RecallGraph AI

## One-Sentence Pitch

RecallGraph AI is a production-style AI engineering project that turns fragmented
public recall and enforcement data into cited product-safety risk briefs using
RAG, deterministic multi-agent orchestration, eval gates, and LLMOps-ready
artifacts.

## What It Solves

Product, retail, insurance, legal, and operations teams need to monitor safety
signals across fragmented public sources. Recall records, enforcement notices,
complaints, agency text, tables, and future PDFs/images use inconsistent formats
and terminology. RecallGraph AI shows how to normalize those signals, retrieve
grounded evidence, generate cited briefs, and prove quality with repeatable
local gates before adding model-provider variance.

## Current Validated State

- Phase 25 local scaffold complete.
- No credentials, cloud resources, paid model APIs, or live network calls are
  required for the default demo.
- `make validate` passes with 85 tests and 2 expected optional-dependency skips.
- Cached fixture coverage spans 4 / 4 configured local sources: CPSC, openFDA
  food, openFDA device, and NHTSA.
- Docker-backed pgvector parity is available as an explicit optional target,
  not part of default validation.

## What The System Demonstrates

- RAG over source-shaped public product-safety records.
- Source adapters, normalization, chunking, metadata, and local durable storage.
- Hybrid retrieval and labeled retrieval evaluation.
- Deterministic multi-agent workflow with planner, retriever, evidence verifier,
  risk scorer, and report writer.
- Citation faithfulness checks that catch unsupported controlled risk terms and
  unlinked source mentions.
- LLMOps patterns: trace envelopes, JSONL spans, eval reports, readiness gates,
  performance budgets, audit events, and recovery/backfill drills.
- Production path for FastAPI, LangGraph, Postgres/pgvector, queues, object
  storage, hosted audit sinks, observability, and CI eval gates.

## Hugging Face Task Mapping

- Document Question Answering: cited answers over recall/enforcement evidence.
- Visual Document Retrieval: planned extension for PDFs, labels, and notices.
- Table Question Answering: planned extension for enforcement tables and filings.
- Text Classification and Zero-Shot Classification: risk taxonomy and severity
  labels.
- Sentence Similarity and Text Ranking: retrieval ranking and relevance evals.
- Summarization: cited risk brief generation.
- Image-to-Text and Image Classification: planned extension for labels, product
  images, and warning documents.
- Time Series Forecasting: planned extension for recall-volume trend analysis.
- Graph Machine Learning: planned extension for entity and supplier risk graphs.

## Evidence Map

| Claim | Evidence |
|------|----------|
| Default demo is reproducible | `make validate` |
| RAG answer path works | `PYTHONPATH=src python3 -m recallgraph_ai demo` |
| Retrieval quality is measured | `PYTHONPATH=src python3 -m recallgraph_ai retrieval-report` |
| Citation faithfulness is gated | `PYTHONPATH=src python3 -m recallgraph_ai faithfulness-report` |
| Local readiness is explicit | `PYTHONPATH=src python3 -m recallgraph_ai readiness-report --project-root .` |
| Backfills are retry-safe | `PYTHONPATH=src python3 -m recallgraph_ai backfill-drill --report-path outputs/backfill_report.json` |
| Recovery is tested | `PYTHONPATH=src python3 -m recallgraph_ai recovery-drill --project-root . --report-path outputs/recovery_report.json` |
| Audit events are redacted | `PYTHONPATH=src python3 -m recallgraph_ai audit-drill --project-root . --report-path outputs/audit_report.json` |
| Production retrieval path is available | `make pgvector-parity` after Docker approval |

## Senior AI Engineering JD Mapping

- Build RAG systems over heterogeneous operational data.
- Design agent workflows with explicit state, tools, traceability, and fallback
  behavior.
- Own eval harnesses for retrieval quality, answer quality, and faithfulness.
- Add LLMOps telemetry before production model calls become a black box.
- Build data ingestion and backfill patterns with idempotency and source
  readiness checks.
- Design backend contracts, storage schemas, rate limits, recovery, audit, and
  production deployment paths.
- Keep local, CI, Docker, and hosted environments separated by explicit gates.

## Resume-Ready Impact Metrics

Use these as verified local metrics:

- Passed 85 local tests and 2 expected optional-dependency skips through
  `make validate`.
- Passed 4 / 4 labeled retrieval cases in the Docker pgvector parity target when
  Docker is approved.
- Passed local backfill drill with 4 records, 8 chunks, 4 raw payloads, and 2
  ingestion-run history rows across two idempotent runs.
- Passed local recovery drill with restored records, chunks, raw payloads, agent
  run history, and a grounded restored query.
- Passed local audit drill with required query/eval/readiness/recovery events
  and no prohibited metadata keys.
- Generated a portfolio review bundle with cited answer output, eval reports,
  retrieval report, faithfulness report, trace spans, source specs, graph
  contract, readiness report, and static workbench artifact.

## Deliberately Deferred

- Live source completeness claims.
- Production authentication, tenancy, RLS, and hosted audit retention.
- Always-on model calls and provider-specific tracing.
- Large-scale ingestion queues, DLQs, and worker concurrency.
- Production Next.js analyst workbench.
- Visual retrieval, graph ML, and forecasting extensions.

The current project is intentionally a strong local AI engineering baseline,
not a hosted safety-alert product.
