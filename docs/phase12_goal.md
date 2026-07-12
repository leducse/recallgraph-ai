# Phase 12 Goal: Public Source Fetch Budget And Backoff

## Bounded Objective

Add dependency-free source-fetch budget and backoff controls before any live
public API fixture fetches are used.

## Must Build Now

- Source-specific fetch policy for CPSC, openFDA, and NHTSA.
- Per-request result caps, daily budget units, and minimum interval backoff.
- Dry-run budget decision included in `fetch-fixture` output.
- Live fetch path blocked when the policy denies a request.
- Tests for limit capping, backoff, daily budget exhaustion, and overlarge
  requests.

## Must Not Build In This Phase

- Do not make live public API calls.
- Do not add Redis, queues, schedulers, or cloud workers.
- Do not persist budgets across process restarts yet.
- Do not start Docker or a server.

## Validation

```bash
make validate
PYTHONPATH=src python3 -m unittest tests.test_fetcher
```

## Done State

Phase 12 is done when:

- Dry-run fetch plans show both the URL/output path and budget decision.
- Live fetch helpers enforce the policy before network access.
- Tests prove per-source backoff and budget behavior.
- Documentation records that persistent distributed quotas are still deferred.
