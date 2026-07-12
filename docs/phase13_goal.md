# Phase 13 Goal: Source Freshness And Degraded Mode Readiness

## Scope

Build the smallest dependency-free availability slice that shows how the
product would reason about public-source outages and stale cached data.

## Must Build Now

- Cached source freshness inspection for configured CPSC, openFDA, and NHTSA
  sources.
- Per-source status values for `ready`, `stale`, `missing`, and `degraded`.
- Service-level readiness metadata on `/health` without changing process
  liveness semantics.
- Enriched `/sources` output that includes records indexed, fixture count,
  freshness, and degraded-mode flags.
- CLI smoke command for source health.
- Focused tests for ready, stale, malformed, and API readiness behavior.
- Documentation explaining how this maps to production health checks and
  outage runbooks.

## Explicitly Out Of Scope

- Live public API calls.
- External uptime checks.
- Alert delivery.
- Redis, queues, or hosted workers.
- Optional FastAPI or LangGraph runtime installs.
- Docker, deploys, or GitHub remote-state changes.

## Done State

- `make validate` passes.
- `PYTHONPATH=src python3 -m recallgraph_ai source-health` prints a local
  source readiness report.
- `/health` includes process liveness plus source readiness summary.
- `/sources` includes per-source freshness and degraded-mode metadata.
