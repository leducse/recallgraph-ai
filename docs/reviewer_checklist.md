# Reviewer Checklist

## Quick Review Path

1. Read `README.md` for the project overview and runnable commands.
2. Read `docs/portfolio_package.md` for the recruiter/interviewer summary.
3. Run `make validate`.
4. Inspect `outputs/portfolio_review/portfolio_summary.md` after validation.
5. Open `docs/demo_script.md` for the talk track.
6. Open `project_context.md` for architecture and continuation context.

## What To Verify

- The repo is not just an LLM API wrapper.
- The default path runs without credentials, paid model APIs, or live network
  calls.
- Retrieval, answer quality, and citation faithfulness are separate gates.
- Agent orchestration has inspectable state and trace artifacts.
- Ingestion has source-shaped fixtures, normalization, raw payload persistence,
  idempotent backfill behavior, and source readiness checks.
- Production concerns are represented without pretending the local demo is
  already a hosted product.

## Strong Evidence

- `make validate` passes.
- `outputs/portfolio_review/manifest.json` lists generated review artifacts.
- `outputs/backfill_report.json` shows source coverage and idempotent reruns.
- `outputs/recovery_report.json` shows export/restore/query recovery.
- `outputs/audit_report.json` shows redacted event coverage.
- `outputs/pgvector_parity_report.json` shows live pgvector parity when Docker
  has been approved and run.

## Questions This Project Answers

- Can the engineer design a RAG system around real operational data?
- Can the engineer separate ingestion, retrieval, orchestration, evaluation,
  observability, and deployment concerns?
- Can the engineer build eval gates before scaling model calls?
- Can the engineer explain what is production-ready now and what is still
  deferred?
- Can the engineer make the project reproducible for another reviewer?

## Claims Not Made

- This is not an official recall completeness system.
- This is not a hosted multi-tenant production app yet.
- This is not a benchmark of a specific commercial LLM.
- This is not a visual retrieval, graph ML, or forecasting implementation yet;
  those are roadmap extensions.
