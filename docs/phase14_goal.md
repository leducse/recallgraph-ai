# Phase 14 Goal: API-Backed Analyst Workbench

## Scope

Add the smallest usable product surface that is backed by the real local API
service without installing frontend packages, starting a dev server, or
claiming this is the final production frontend.

## Must Build Now

- A dependency-free `/workbench` route served by the local API service.
- HTML, CSS, and JavaScript that call the existing `/health`, `/sources`,
  `/evals/latest`, and `/query` contracts.
- Query form with top-k and source-filter controls.
- Risk brief, citation, trace, eval, source readiness, and raw payload views.
- Stdlib server support for non-JSON `text/html` responses.
- Optional FastAPI route spec support without requiring FastAPI to be installed.
- Unit and smoke tests that prove the workbench references the real API
  contracts.

## Explicitly Out Of Scope

- Node, npm, Next.js, React, Tailwind, Playwright, or browser installs.
- Starting a local dev server for visual verification.
- External assets, CDNs, hosted deployments, or analytics.
- Authentication, multi-user state, saved queries, or org-level permissions.

## Done State

- `/workbench` returns HTML from the shared API service.
- The stdlib server can send HTML without breaking JSON endpoints.
- FastAPI route specs include `/workbench`.
- `make validate` passes.

## Production Follow-On

Replace this dependency-free route with a Next.js analyst workbench after
frontend dependency approval. Keep the same service contracts so the UI
migration is mostly presentation and state management, not backend rewiring.
