# Phase 21 Goal: Docker Pgvector Retrieval Parity

## Scope

Add a Docker-backed validation gate that proves the target Postgres/pgvector
schema can store the sample recall corpus and retrieve the same labeled evidence
expected by the local retrieval eval suite.

## Why This Phase Exists

The local demo has a dependency-free retrieval baseline. The production path
claims Postgres, `tsvector`, and pgvector. This phase bridges those claims with a
live container check while keeping normal `make validate` fast and Docker-free.

## Built In This Phase

- `scripts/validate_pgvector_parity.py`
- `tests/test_pgvector_parity.py`
- `make pgvector-parity`
- saved report artifact: `outputs/pgvector_parity_report.json`

## Boundaries

- Requires Docker approval because it starts/uses the local Compose Postgres
  service.
- Not included in default `make validate`.
- Does not install `psycopg` or optional runtime dependencies.
- Does not call model providers or create embeddings.
- Seeds only local synthetic public-demo records.

## Validation

```bash
PYTHONPATH=src python3 -m unittest tests.test_pgvector_parity
make pgvector-parity
```

## Current Result

- pgvector extension: present.
- `evidence_chunks.embedding`: `vector`.
- `evidence_chunks.text_search`: `tsvector`.
- seeded records: 4.
- seeded chunks: 8.
- retrieval cases passed: 4 / 4.
- mean recall@k: 1.0.
- mean reciprocal rank: 1.0.

## Interview Explanation

"I kept the default demo dependency-free, but I still validated the production
retrieval path. The pgvector parity target starts the local Postgres container,
seeds the same sample records, checks the vector and full-text columns, and runs
the labeled retrieval cases against SQL ranking. It stays outside default CI
because Docker is an explicit external dependency."
