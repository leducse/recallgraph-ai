# Demo Script

## Demo Goal

Show that RecallGraph AI is more than an API wrapper: it has data ingestion,
retrieval, multi-agent reasoning, evaluation, LLMOps artifacts, and production
boundaries that can be explained and validated locally.

## Setup

```bash
cd /Users/scottleduc/Projects/portfolio/recallgraph-ai
```

The default demo does not need credentials, cloud resources, paid model APIs, or
live network calls.

## Five-Minute Demo

1. Open with the problem:

   "RecallGraph AI helps teams triage public product-safety risk by turning
   fragmented recall and enforcement records into cited risk briefs."

2. Run the main validation gate:

   ```bash
   make validate
   ```

   Expected result: all local commands pass, with 85 tests and 2 expected
   optional-dependency skips.

3. Show the user-facing answer:

   ```bash
   PYTHONPATH=src python3 -m recallgraph_ai demo
   ```

   Talking point: the answer includes citations and an agent trace, not just a
   free-form completion.

4. Show the eval boundary:

   ```bash
   PYTHONPATH=src python3 -m recallgraph_ai retrieval-report
   PYTHONPATH=src python3 -m recallgraph_ai faithfulness-report
   ```

   Talking point: retrieval quality and answer faithfulness are measured
   separately so failures are diagnosable.

5. Close with the production distinction:

   ```bash
   PYTHONPATH=src python3 -m recallgraph_ai readiness-report --project-root .
   ```

   Talking point: the repo can be locally demo-ready while honestly keeping
   `production_ready` false until hosted security, auth, and operations exist.

## Ten-Minute Demo

Use the five-minute path, then add:

```bash
PYTHONPATH=src python3 -m recallgraph_ai trace-demo --format jsonl
PYTHONPATH=src python3 -m recallgraph_ai source-health
PYTHONPATH=src python3 -m recallgraph_ai backfill-drill --report-path outputs/backfill_report.json
PYTHONPATH=src python3 -m recallgraph_ai audit-drill --project-root . --report-path outputs/audit_report.json
```

Talking points:

- Trace exports make agent behavior reviewable.
- Source health separates process liveness from data readiness.
- Backfill proves source coverage, raw payload persistence, idempotent reruns,
  and ingestion-run history.
- Audit events capture actor/action/resource/outcome/request ID without logging
  raw prompts or answers.

## Twenty-Minute Deep Dive

Use the ten-minute path, then walk the repo:

- `src/recallgraph_ai/ingestion/`: source adapters, fixture loading, and
  backfill behavior.
- `src/recallgraph_ai/retrieval/`: hybrid retrieval and ranking.
- `src/recallgraph_ai/agents/`: deterministic planner/retriever/verifier/scorer
  workflow and optional LangGraph boundary.
- `src/recallgraph_ai/evaluation/`: retrieval, answer, and faithfulness evals.
- `src/recallgraph_ai/ops/`: LLMOps-style trace, readiness, performance,
  recovery, audit, and portfolio-bundle artifacts.
- `db/migrations/001_init_pgvector.sql`: production Postgres/pgvector target.

Optional Docker-backed proof, only after Docker is open and approved:

```bash
make pgvector-parity
```

## Commands Not To Run Without Explicit Approval

- `PYTHONPATH=src python3 -m recallgraph_ai serve --port 8088`
- `make pgvector-parity`
- `PYTHONPATH=src python3 -m recallgraph_ai fetch-fixture --allow-network ...`
- Any dependency installation command such as `pip install -e ".[api]"`.
- Any cloud deploy or hosted database mutation.

## Interview Close

"I kept the first version deterministic so the data contracts, retrieval quality,
agent trace, and eval harness are explainable. The system is ready for provider
models, LangGraph runtime execution, and pgvector scale-out, but those are gated
behind explicit dependency and deployment decisions."
