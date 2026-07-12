# Phase 15 Goal: Workbench Runtime Verification

## Scope

Verify the API-backed workbench as a running localhost app, not just as a
renderer function or static artifact.

## Must Build Now

- A repeatable runtime smoke script for a running local server.
- A non-default `make workbench-runtime-smoke` target.
- Quiet browser behavior for normal workbench loads, including favicon
  handling.
- Deterministic initial tab selection so the Risk Brief is visible after load.
- Mobile layout adjustment for stacked query controls.
- Browser verification notes for page load, API calls, form behavior, console
  status, and responsive layout.

## Explicitly Out Of Scope

- Adding Playwright as a project dependency.
- Including localhost binding in default `make validate`.
- Installing Node, Next.js, or browser test packages.
- Deploying or using external services.

## Done State

- The local server can serve `/workbench` with no browser console warnings or
  errors in the verified path.
- The workbench calls `/health`, `/sources`, `/evals/latest`, and `/query` with
  200 responses.
- A manual query update changes the visible cited brief.
- Mobile viewport inspection shows stacked controls and visible cited evidence.
- `make validate` remains green.

## Runtime Command

Run only after the local server is already running:

```bash
python3 scripts/validate_workbench_runtime.py
```

In this sandbox, starting or probing localhost requires explicit approval. That
is why this target is not included in default CI validation.
