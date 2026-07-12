# Phase 23 Goal: Local Recovery Drill

## Scope

Add a dependency-free recovery drill that proves RecallGraph AI can export its
local public-demo store, restore it into a fresh SQLite database, and still
answer a cited RAG query from the restored data.

## Why This Phase Exists

Production systems need a recovery story. A portfolio demo should not claim
hosted disaster recovery, but it can still prove the recovery shape: backup
artifact creation, restore completeness, and application usability after
restore.

## Built In This Phase

- `src/recallgraph_ai/ops/recovery.py`
- `recovery-drill` CLI command
- `scripts/validate_recovery_drill.py`
- `make recovery-smoke`, included in `make validate`
- `tests/test_recovery.py`
- generated artifacts:
  - `outputs/recovery_report.json`
  - `outputs/recovery_snapshot.json`

## Boundaries

- No credentials.
- No live public API calls.
- No Docker or cloud services required.
- No hosted backup or RTO/RPO claim.
- Uses public demo fixtures only.

## Validation

```bash
PYTHONPATH=src python3 -m unittest tests.test_recovery
PYTHONPATH=src python3 -m recallgraph_ai recovery-drill --project-root . --report-path outputs/recovery_report.json
PYTHONPATH=src python3 scripts/validate_recovery_drill.py
make recovery-smoke
```

## Current Result

- recovery gate status: pass
- exported records: 4
- exported chunks: 8
- exported raw source payloads: 4
- exported agent runs: 1
- restored records: 4
- restored chunks: 8
- restored raw source payloads: 4
- restored query severity: high
- restored query first citation source: CPSC

## Interview Explanation

"I added a local recovery drill because backups are only credible if restore is
tested. The drill seeds the local public-demo store, exports every persisted
table to a JSON snapshot, restores that snapshot into a fresh SQLite database,
compares source and restored stats, then runs the RAG workflow against the
restored chunks. It avoids claiming hosted disaster recovery, but it demonstrates
the operational pattern."
