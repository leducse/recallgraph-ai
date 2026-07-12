# Release Readiness

RecallGraph AI includes a local release readiness report.

The report is intentionally split into two claims:

- `local_demo_ready`: whether the current local portfolio demo can be reviewed.
- `production_ready`: whether the system is safe for hosted multi-user
  production use.

The current build can be local-demo ready while still explicitly not
production-ready.

## Command

```bash
PYTHONPATH=src python3 -m recallgraph_ai readiness-report --project-root .
```

## Required Gates

Required gates must pass for `local_demo_ready: true`:

- retrieval quality
- answer quality
- citation faithfulness
- performance budget
- local security boundary

## Advisory Gates

Advisory gates do not block local demo readiness, but they identify limits that
matter for production interpretation:

- source fixture health

The current source-health gate passes because cached fixtures cover all four
configured local sources. This is still not a production source-completeness
claim; live ingestion SLOs, outage handling, and freshness persistence remain
future production work.

## Deferred Gates

Deferred gates document controls that are intentionally not part of the local
demo:

- hosted auth
- row-level security
- hosted audit sink
- dependency scanning
- secret rotation
- hosted backup restore drills
- external observability

## Current Baseline

The current readiness report shows:

- local demo ready: true
- production ready: false
- required gates passed: 5 / 5
- advisory warnings: 0
- deferred gates: 1

## Interview Explanation

"I built a release readiness report that separates local demo readiness from
production readiness. Retrieval, answer eval, faithfulness, performance, and
local security boundaries are required. Source fixture health currently passes
for the local cached corpus, but it stays advisory because this is not live
production ingestion. A local audit trail now exists, but hosted auth, RLS,
hosted audit storage, and observability are explicitly deferred, so the report
avoids pretending the portfolio demo is production-secure."
