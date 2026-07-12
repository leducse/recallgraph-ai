# Phase 20 Goal: Release Readiness Gate

## Scope

Add an aggregate release readiness report that explains whether the current
build is ready as a local portfolio demo while staying honest that it is not
production-ready.

## What Exists Now

- Retrieval quality gate.
- Answer quality gate.
- Citation faithfulness gate.
- Performance budget gate.
- Security posture report.
- Source-health report.
- Portfolio bundle.

## Build Now

- `recallgraph_ai.ops.readiness` for aggregate readiness gates.
- `readiness-report` CLI command.
- `scripts/validate_readiness_report.py` guard.
- `make readiness-smoke` included in `make validate`.
- Portfolio bundle artifact `readiness_report.json`.
- Workbench readiness section.
- Tests for current readiness and required-gate failure summarization.

## Defer

- Hosted deployment readiness.
- Auth/RLS readiness.
- Backup restore drills.
- External observability dashboards.
- Live-source completeness claims.

## Validation

```bash
PYTHONPATH=src python3 -m unittest tests.test_readiness
PYTHONPATH=src python3 -m recallgraph_ai readiness-report --project-root .
PYTHONPATH=src python3 scripts/validate_readiness_report.py
make validate
```

## Done State

The default validation path fails if any required local portfolio demo gate
fails. The report marks `local_demo_ready: true` only when required gates pass,
and always marks `production_ready: false` until hosted production controls
exist.
