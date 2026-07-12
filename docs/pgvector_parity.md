# Pgvector Retrieval Parity

RecallGraph AI includes a live Docker-backed parity check for the target
Postgres/pgvector retrieval path.

## Command

```bash
make pgvector-parity
```

The command starts the local Compose `postgres` service, seeds the sample records
and evidence chunks, verifies the schema, runs labeled retrieval cases through
Postgres full-text ranking, prints a JSON report, and writes:

```text
outputs/pgvector_parity_report.json
```

## What It Checks

- pgvector extension is installed.
- `evidence_chunks.embedding` is a `vector` column.
- `evidence_chunks.text_search` is a `tsvector` column.
- sample records and chunks can be inserted into Postgres.
- labeled retrieval cases pass against SQL ranking.

## Current Baseline

- gate status: pass.
- retrieval cases: 4 / 4 pass.
- mean recall@k: 1.0.
- mean reciprocal rank: 1.0.
- seeded records: 4.
- seeded chunks: 8.

## Query Semantics

The local retriever uses token overlap. The Postgres parity check mirrors that
with an OR-shaped `to_tsquery` rather than a strict all-term `plainto_tsquery`.
That matters because real analyst queries often include extra context terms that
should not hide a relevant record.

## What This Does Not Claim

- It does not validate embedding model quality yet.
- It does not compare vector similarity results yet because no model-provider
  embeddings are generated in the local demo.
- It does not tune `ivfflat` index parameters.
- It does not replace larger retrieval eval corpora.
- It is intentionally outside default `make validate` because Docker remains an
  explicit external dependency.

## Production Target

Later production slices should add embedding backfills, vector similarity parity,
source-specific recall@k, larger labeled corpora, index explain-plan checks, and
latency budgets against the hosted database.
