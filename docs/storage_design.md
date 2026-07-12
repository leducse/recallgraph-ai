# Storage Design

RecallGraph AI needs two storage modes:

- A dependency-free local store for tests and early demos.
- A production-shaped Postgres/pgvector store for retrieval, source history,
  traces, and evals.

## Current Local Store

Implementation: `src/recallgraph_ai/storage/sqlite_repo.py`

Tables:

- `recall_records`: normalized records from source adapters.
- `evidence_chunks`: searchable chunks used by the retrieval index.
- `source_payloads`: raw source-shaped payloads for reproducibility.
- `agent_runs`: generated risk briefs and trace payloads.
- `eval_runs`: future eval summary history.
- `ingestion_runs`: fixture/live backfill run history.

Raw payload persistence is idempotent by payload hash. Re-running fixture
ingestion should not inflate distinct payload counts, which mirrors the
production need to make backfills safe to retry.

Validation:

```bash
make storage-smoke
make fixture-smoke
make backfill-smoke
python3 -m unittest tests.test_storage tests.test_fixtures
```

## Production Store

Migration: `db/migrations/001_init_pgvector.sql`

Adapter: `src/recallgraph_ai/storage/postgres_repo.py`

Target:

- Postgres for operational records and trace history.
- `pgvector` for embedding search.
- `tsvector` for keyword search.
- JSONB metadata for source-specific fields.
- Object storage later for PDFs, images, and large source payloads.

The Postgres adapter is optional and imports `psycopg` lazily, so the local
demo and tests still run without database dependencies.

Install the optional dependency when a real database is available:

```bash
python -m pip install -e '.[postgres]'
```

Static migration validation:

```bash
make migration-static
```

Live migration validation, after Scott explicitly approves Docker use:

```bash
make migration-live
```

Live pgvector retrieval parity, after Scott explicitly approves Docker use:

```bash
make pgvector-parity
```

Local dev database:

```bash
docker compose up -d postgres
```

Connection target:

```text
postgresql://recallgraph:recallgraph_dev_password@localhost:5438/recallgraph
```

Do not put real credentials in this file. The password above is a local
development placeholder only.

Live migration validation is intentionally behind the external dependency gate:
ask Scott before starting Docker Desktop or running `docker compose up`.

## Why This Matters

This turns the RAG demo into a system with durable state:

```text
raw source payload
  -> normalized record
  -> evidence chunks
  -> embeddings and full-text index
  -> agent run
  -> eval result
  -> ingestion run history
```

That chain is what lets an AI engineer debug failures:

- Did ingestion miss the source?
- Did normalization drop a field?
- Did retrieval fail?
- Did the agent cite weak evidence?
- Did evals catch the regression?

## Local Recovery Drill

Dependency-free local recovery validation:

```bash
make recovery-smoke
```

The drill writes:

- `outputs/recovery_report.json`
- `outputs/recovery_snapshot.json`
- `data/local/recovery_source.sqlite`
- `data/local/recovery_restored.sqlite`

It validates:

- snapshot creation
- expected table coverage
- source/restored record, chunk, and raw-payload counts
- restored query usability through the RAG workflow

## Local Backfill Drill

Dependency-free local backfill validation:

```bash
make backfill-smoke
```

The drill writes:

- `outputs/backfill_report.json`
- `data/local/backfill.sqlite`

It validates:

- cached fixtures load for all configured sources
- records, chunks, and raw payloads are persisted
- a second run is idempotent
- ingestion run history is written

This is the local version of a production scheduled worker. The production
target should add queues, retries, DLQs, source cursors, persistent quota state,
and worker-concurrency controls.

## Production Risks

- Embedding dimension must match the selected embedding model. The current
  migration uses `VECTOR(1536)` as a common OpenAI-compatible target; change it
  if using a Hugging Face embedding model with a different dimension.
- The `ivfflat` index should be tuned after real row counts are known.
- Raw PDF and image payloads should move to object storage, not Postgres JSONB.
- Source payload retention needs a policy once live ingestion is enabled.
- Hosted Postgres backup and restore still need scheduled jobs, retention,
  measured RTO/RPO, and staging restore drills.

## Phase 3 Validation Status

Completed without external services:

- Postgres SQL and parameter mapping tests.
- Static pgvector migration shape validation.
- Docker Compose config validation.

Completed after Scott opened Docker Desktop:

- `pgvector` extension exists in the local Postgres container.
- Tables exist: `agent_runs`, `eval_runs`, `evidence_chunks`,
  `ingestion_runs`, `recall_records`, `source_payloads`, and `source_states`.
- `evidence_chunks.embedding` is a `vector` column.
- `evidence_chunks.text_search` is a `tsvector` column.
- Expected primary, GIN, and ivfflat indexes exist.
- Sample records and chunks seed into Postgres.
- Docker-backed retrieval parity passes 4 / 4 labeled cases with mean recall@k
  1.0 and mean reciprocal rank 1.0.

Still not automatic:

- `make migration-live` is intentionally excluded from `make validate` because
  it starts/uses Docker and remains behind the external dependency gate.
- `make pgvector-parity` is also excluded from `make validate` because it
  starts/uses Docker and writes a generated report artifact.
