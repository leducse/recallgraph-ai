# Phase 25 Goal: Idempotent Local Backfill

## Goal

Add a dependency-free local backfill drill that proves RecallGraph AI can load
cached source fixtures into durable storage, rerun the same job safely, and keep
run-level evidence for operators.

## Why This Phase Exists

Production ingestion is not a one-off script. Real source backfills are retried,
scheduled, interrupted, and replayed. The system needs idempotency before it
needs a queue.

This phase keeps the claim bounded: it proves the local worker shape with cached
fixtures. It does not claim live scheduled ingestion, queue workers, DLQs,
source cursors, or distributed locks.

## Scope

- `src/recallgraph_ai/ingestion/backfill.py`
- `backfill-drill` CLI command
- `scripts/validate_backfill_drill.py`
- `make backfill-smoke`, included in `make validate`
- `tests/test_backfill.py`
- `ingestion_runs` table in SQLite and the Postgres-shaped migration
- Postgres SQL mapping for ingestion-run history
- Generated artifacts:
  - `outputs/backfill_report.json`
  - `data/local/backfill.sqlite`

## Out Of Scope

- Live public API fetching.
- Scheduler.
- Queue worker.
- Dead-letter queue.
- Distributed lock.
- Persistent source cursor.
- Hosted worker deployment.

## Validation

```bash
PYTHONPATH=src python3 -m unittest tests.test_backfill tests.test_storage tests.test_recovery tests.test_postgres_repo
PYTHONPATH=src python3 -m recallgraph_ai backfill-drill --report-path outputs/backfill_report.json
PYTHONPATH=src python3 scripts/validate_backfill_drill.py
PYTHONPATH=src python3 scripts/validate_migration.py
make backfill-smoke
make validate
```

## Current Measured Result

- backfill gate status: pass
- configured source coverage: 4 / 4
- first run: 4 records, 8 chunks, 4 raw payloads
- second run: 4 records, 8 chunks, 4 raw payloads
- ingestion run history rows: 2
- missing required sources: 0

## Interview Explanation

"I added a local backfill drill because ingestion workers have to be safe to
retry. The drill loads cached fixtures for every configured source, persists
records, chunks, and raw payloads, reruns the same job, and verifies that counts
do not inflate. It also writes ingestion-run history so there is operator
evidence for each attempt. The production version would add queues, DLQs,
source cursors, persistent quota state, and worker concurrency controls."
