# Recovery Drill

RecallGraph AI includes a dependency-free local recovery drill.

The drill creates a source SQLite store from cached public fixtures, writes a
portable JSON snapshot, restores that snapshot into a fresh SQLite database, and
then runs the RAG workflow against the restored chunks.

## Command

```bash
PYTHONPATH=src python3 -m recallgraph_ai recovery-drill --project-root . --report-path outputs/recovery_report.json
```

`make validate` also runs:

```bash
make recovery-smoke
```

## Artifacts

- `outputs/recovery_report.json`
- `outputs/recovery_snapshot.json`
- `data/local/recovery_source.sqlite`
- `data/local/recovery_restored.sqlite`

`outputs/` and `data/local/` are ignored generated artifact directories.

## What It Checks

- source store was seeded with public fixture records, chunks, raw payloads, and
  an agent run
- backup snapshot was written
- all expected tables are present in the snapshot
- restored stats match source stats
- restored chunks still support a grounded cited query

## Current Baseline

- gate status: pass
- records: 4 source, 4 restored
- chunks: 8 source, 8 restored
- raw source payloads: 4 source, 4 restored
- agent runs in snapshot: 1
- restored query severity: high
- restored query first citation source: CPSC

## Production Target

The local drill proves the recovery shape. A hosted version should add:

- scheduled Postgres backups
- retention policy
- restore drills against a staging environment
- measured recovery time objective
- measured recovery point objective
- object-storage backup policy for raw PDFs/images/source artifacts
- incident runbook and alert evidence
