# API Contracts

The current implementation exposes a CLI, Python package, and dependency-free
local JSON API service. These API contracts define the target FastAPI surface so
the frontend, eval harness, and backend can evolve independently.

Local API command:

```bash
PYTHONPATH=src python3 -m recallgraph_ai serve --port 8088
```

## `GET /workbench`

Return the dependency-free local analyst workbench.

Response:

```text
content-type: text/html; charset=utf-8
```

The workbench is a served HTML/CSS/JavaScript surface backed by the real local
API contracts:

- `GET /health`
- `GET /sources`
- `GET /evals/latest`
- `POST /query`

Production target: replace this with a Next.js analyst workbench after
frontend dependency approval while preserving these backend contracts.

## `POST /query`

Ask a product-safety question.

Request:

```json
{
  "question": "Which recalled products show fire or burn risk?",
  "top_k": 5,
  "source_filters": ["cpsc", "openfda_food"]
}
```

Response:

```json
{
  "question": "Which recalled products show fire or burn risk?",
  "answer": "The strongest matched risk is...",
  "severity": "high",
  "confidence": 0.74,
  "citations": [
    {
      "source": "cpsc",
      "record_id": "DEMO-CPSC-1001",
      "title": "DemoPower Portable Power Banks Recalled...",
      "url": "https://example.local/cpsc/demo-power",
      "text": "The lithium-ion battery can overheat..."
    }
  ],
  "trace": [
    {
      "agent": "planner",
      "decision": "Identified risk dimensions",
      "evidence_ids": [],
      "notes": "fire, burn"
    }
  ]
}
```

## `GET /sources`

Return source health and ingestion freshness.

Response:

```json
{
  "sources": [
    {
      "name": "cpsc",
      "status": "ready",
      "reason": "cached source fixtures are available",
      "last_success_at": "2026-07-05T20:27:41Z",
      "latest_event_date": "2025-10-08",
      "records_indexed": 1,
      "fixture_count": 1,
      "degraded_mode": false,
      "limitations": ["Tests should use cached fixtures rather than live calls."]
    }
  ]
}
```

Status values:

- `ready`: cached fixtures are present and fresh enough for the local demo.
- `stale`: cached fixtures are usable but older than the configured freshness
  window.
- `missing`: no cached fixture exists for the configured source.
- `degraded`: fixture parsing or normalization failed.

The local implementation uses fixture modification time as a stand-in for
ingestion success time. Production workers should store this explicitly in a
shared database.

## `GET /health`

Return process liveness plus source readiness summary.

Response:

```json
{
  "status": "ok",
  "service": "recallgraph-ai",
  "readiness": "degraded",
  "degraded_mode": true,
  "source_summary": {
    "source_count": 4,
    "available_source_count": 3,
    "ready_source_count": 3,
    "stale_source_count": 0,
    "missing_source_count": 1,
    "degraded_source_count": 0
  }
}
```

`status` is liveness: the process can answer. `readiness` is dependency health:
source caches may be missing or stale while the local demo still runs in a
degraded mode.

## `POST /ingestion/backfill`

Start a bounded source backfill. This should be admin/service-account only in a
hosted version.

Request:

```json
{
  "source": "cpsc",
  "start_date": "2024-01-01",
  "end_date": "2024-12-31",
  "dry_run": true
}
```

Response:

```json
{
  "job_id": "backfill-2026-07-05-cpsc",
  "status": "queued",
  "dry_run": true
}
```

## `GET /evals/latest`

Return the latest offline evaluation summary.

Response:

```json
{
  "suite": "sample-risk-qa",
  "case_count": 3,
  "passed": 3,
  "failed": 0,
  "mean_expected_term_coverage": 0.89,
  "mean_source_coverage": 1.0,
  "generated_at": "2026-07-05T00:00:00Z"
}
```

## Error Model

All errors should share a stable shape:

```json
{
  "error": {
    "code": "invalid_source_filter",
    "message": "Unknown source filter: cpscc",
    "request_id": "req_123"
  }
}
```

## Request Metadata And Rate Limiting

The local API service now carries request metadata through a `RequestContext`.
Server adapters can pass:

- `client_id`, from `x-client-id` or the remote address.
- `request_id`, from `x-request-id` or a generated local ID.

Responses include `x-request-id` headers. Expensive endpoints are protected by a
dependency-free in-memory fixed-window limiter:

- `POST /query`: 30 requests per 60 seconds per client.
- `GET /evals/latest`: 10 requests per 60 seconds per client.

Rate-limited response:

```json
{
  "error": {
    "code": "rate_limited",
    "message": "Rate limit exceeded for POST /query",
    "request_id": "local_abc123",
    "retry_after_seconds": 60
  }
}
```

Rate-limit responses also include:

```text
retry-after
x-ratelimit-limit
x-ratelimit-remaining
x-ratelimit-reset
```

Production target: replace the in-memory limiter with gateway, Redis, or
provider-native limits once auth, users, tenants, and hosted deployment exist.

## Versioning

The first hosted API should use `/v1`. Internal agent traces can evolve, but the
brief response contract should remain stable once the UI depends on it.

## FastAPI Adapter

The current Phase 5 app keeps the dependency-free service as the source of truth
and wraps it with an optional FastAPI app factory:

```text
src/recallgraph_ai/api/service.py       # contract and business logic
src/recallgraph_ai/api/fastapi_app.py   # optional FastAPI wrapper
```

Install optional API dependencies only after approval:

```bash
python -m pip install -e '.[api]'
```

Run the optional FastAPI app:

```bash
PYTHONPATH=src python3 -m recallgraph_ai serve-fastapi --port 8090
```

FastAPI/Uvicorn were not installed during Phase 5. Route-contract tests run
without them.

## Fixture Fetching

Public API fixture fetching is currently a CLI-only operations path, not a
hosted API endpoint.

Dry-run example:

```bash
PYTHONPATH=src python3 -m recallgraph_ai fetch-fixture \
  --source openfda_food \
  --search 'recalling_firm:"North Valley Foods"' \
  --limit 1
```

Live network writes require explicit approval and `--allow-network`.

Source freshness smoke:

```bash
PYTHONPATH=src python3 -m recallgraph_ai source-health
```

## Runtime Workbench Smoke

After starting the local server, probe the API-backed workbench path:

```bash
python3 scripts/validate_workbench_runtime.py
```

This command is intentionally not part of default `make validate` because it
requires a running localhost server. In this sandbox, both server binding and
localhost socket probes require explicit approval.

## Security Report

The local CLI can print the current security posture:

```bash
PYTHONPATH=src python3 -m recallgraph_ai security-report --scan-root .
```

The report includes data boundaries, current controls, deferred production
security gaps, and an allowlisted secret-like scan.
