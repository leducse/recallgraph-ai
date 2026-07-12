# Local Backfill Drill

RecallGraph AI includes a dependency-free local backfill drill.

It is not a live ingestion worker. It is a tested local pattern that proves the
core worker properties before adding schedulers, queues, or live source calls.

## What It Does

The drill:

1. Starts with a clean local SQLite database.
2. Loads cached fixtures from every configured source.
3. Normalizes records through the existing source adapters.
4. Builds evidence chunks.
5. Persists normalized records, chunks, and raw source payloads.
6. Writes an `ingestion_runs` row.
7. Runs the same backfill again.
8. Verifies the second run does not duplicate records, chunks, or raw payloads.

## Run It

```bash
PYTHONPATH=src python3 -m recallgraph_ai backfill-drill --report-path outputs/backfill_report.json
```

or:

```bash
make backfill-smoke
```

Artifacts:

- `outputs/backfill_report.json`
- `data/local/backfill.sqlite`

## Gates

The report validates:

- fixtures load for all configured sources
- configured sources are covered
- records, chunks, and raw payloads are written
- rerunning the backfill is idempotent
- ingestion run history is written

## Why This Matters

Ingestion is where many production AI systems quietly fail. If a source fetch is
retried after a timeout, a safe system should not duplicate records or inflate
retrieval evidence. If a scheduled job fails, operators need run history to see
what happened.

This local drill proves those mechanics with cached public fixtures.

## Production Target

A hosted version should add:

- scheduled workers
- source cursors
- retry policy
- dead-letter queue
- persistent quota and backoff state
- distributed locking or idempotency keys
- ingestion metrics and alerts
- admin/service-account permissions

## Current Limitation

The drill proves retry-safe fixture ingestion. It does not prove live source
freshness, network failure handling, queue throughput, or production backfill
cost. Those remain future production controls.
