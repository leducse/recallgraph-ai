# Phase 5 Goal: FastAPI Service Adapter

This document records the bounded goal used for Phase 5 so future runs do not
expand into unrelated layers.

## Scope

Complete only the FastAPI service adapter slice for RecallGraph AI.

## Deliverables

- Preserve the existing dependency-free API service contract.
- Add an optional FastAPI app factory that wraps the existing service.
- Add route-contract tests that do not require FastAPI to be installed.
- Add optional dependency metadata for FastAPI/Uvicorn.
- Add CLI guidance for running the FastAPI app when dependencies are installed.
- Update README, `project_context.md`, `implementation_log.md`, and API docs.

## Boundaries

- Do not continue into frontend, LangGraph, live public API fetching, auth,
  deployment, CI/CD, or cloud work.
- Do not install packages without Scott's explicit approval.
- Do not start a dev server unless Scott explicitly asks.
- If FastAPI is unavailable, keep the adapter optional and document the exact
  install/run commands.

## External Dependency Gate

Before installing FastAPI/Uvicorn or starting a server, ask directly:

```text
I need to install/start <dependency> so I can validate <specific API behavior>.
Do you want to do that now, or should I keep this as a documented optional path?
```

## Done Means

- Phase 5 deliverables exist.
- `make validate` passes without installing FastAPI.
- Docs explain the optional FastAPI run path.
- Stop and wait for approval before starting Phase 6.

