# Phase 17 Goal: Performance Budget And Local Load Model

## Scope

Add a dependency-free performance budget for the local query workflow so
scaling and LLMOps claims are measurable instead of aspirational.

## What Exists Now

- Local deterministic query workflow over sample recall records.
- API, eval, trace, security, source-health, and workbench validation.
- Production stack design with load testing and slow-query tracking identified
  as open scaling work.

## Build Now

- `recallgraph_ai.ops.performance` for benchmark cases, latency percentiles,
  pass/fail budgets, and JSON-ready performance reports.
- `recallgraph_ai perf-report` CLI command.
- `scripts/validate_performance_budget.py` guard.
- `make perf-smoke` included in `make validate`.
- Tests for percentile math, budget failure, and report schema.

## Defer

- Distributed load tests.
- Hosted metrics dashboards.
- OpenTelemetry exporter integration.
- Queue-depth autoscaling tests.
- Load tests against a deployed API.

## Validation

```bash
PYTHONPATH=src python3 -m unittest tests.test_performance
PYTHONPATH=src python3 -m recallgraph_ai perf-report --iterations 5
PYTHONPATH=src python3 scripts/validate_performance_budget.py
make validate
```

## Done State

The repo can produce a repeatable local performance report with p50, p95, mean
latency, success rate, and failing-case details. The default validation path
fails if the deterministic query workflow exceeds the local budget.
