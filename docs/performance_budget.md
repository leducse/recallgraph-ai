# Performance Budget

RecallGraph AI now includes a local performance budget for the deterministic
query workflow.

This is not a replacement for production load testing. It is the first
repeatable signal that answer generation is still fast and healthy while the
architecture evolves.

## Command

```bash
PYTHONPATH=src python3 -m recallgraph_ai perf-report --iterations 5
```

The command returns JSON with:

- schema version
- runtime mode
- budget thresholds
- per-case `mean_ms`, `p50_ms`, `p95_ms`, `max_ms`, and `success_rate`
- pass/fail result per benchmark case
- summary with failing cases

## Default Budget

The local budget is intentionally small and dependency-free:

- p95 latency must stay at or below 250 ms.
- mean latency must stay at or below 100 ms.
- success rate must stay at 100%.

The current benchmark cases cover:

- fire or burn risk
- undeclared allergen recall
- device or vehicle battery failure

## Observed Local Baseline

On a recent standalone performance validator run:

- benchmark cases: 3
- total iterations: 15
- success rate: 100%
- max p95 latency: 0.093 ms
- mean latency across benchmark cases: 0.046 ms
- failing cases: 0

## Why This Matters

Production AI systems fail in ways that unit tests do not catch:

- retrieval gets slower as the corpus grows
- prompt or agent steps become expensive
- retries hide source/provider instability
- dashboards appear late, after latency is already hard to reason about

This local report creates a baseline before adding model providers, vector
databases, workers, and hosted observability.

## Production Target

Later versions should extend this into:

- API load tests against a deployed environment
- query concurrency tests
- ingestion backfill benchmarks
- queue depth and worker throughput checks
- slow query logs
- OpenTelemetry metrics and spans
- model latency and cost budgets

## Interview Explanation

"I treated performance as part of LLMOps. Before adding external model calls or
hosted dashboards, I added a deterministic local performance budget that tracks
p50, p95, mean latency, success rate, and failing benchmark cases. That gives
the project a baseline for scaling discussions and a CI-safe guard against
accidental slowdowns."
