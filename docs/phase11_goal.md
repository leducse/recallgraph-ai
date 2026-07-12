# Phase 11 Goal: API Rate Limiting Readiness

## Bounded Objective

Move rate limiting from production-stack documentation into dependency-free API
behavior for expensive local endpoints.

## Must Build Now

- Request context with `client_id` and request ID support.
- In-memory fixed-window rate limiter for local demo and tests.
- Default limits for `/query` and `/evals/latest`.
- Stable `429 rate_limited` error response with retry headers.
- Tests proving limits are per-client and reset after the configured window.

## Must Not Build In This Phase

- Do not add Redis, API gateways, auth providers, or cloud rate-limit services.
- Do not start a server.
- Do not add user accounts, tenants, or paid tiers.
- Do not deploy or mutate remote infrastructure.

## Validation

```bash
make validate
PYTHONPATH=src python3 -m unittest tests.test_rate_limit
```

## Done State

Phase 11 is done when:

- Expensive API endpoints can be rate-limited by client and endpoint.
- `429` responses include request ID and retry metadata.
- Existing API tests continue to pass.
- Documentation records the local shortcut and production target.
