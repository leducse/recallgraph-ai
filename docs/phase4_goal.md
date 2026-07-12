# Phase 4 Goal: Bounded Public-Source Fixture Fetching

This document records the bounded goal used for Phase 4 so future runs do not
expand into unrelated layers.

## Scope

Complete only the cached public-source fixture fetching slice for RecallGraph
AI.

## Deliverables

- Add a command that can build bounded CPSC, openFDA, and NHTSA public API
  requests.
- Make the command dry-run by default so tests and normal validation do not call
  public APIs.
- Add an explicit network gate, such as `--allow-network`, before a live fetch.
- Save live responses as source-shaped fixtures under `data/fixtures/<source>/`.
- Ensure source-shaped fixtures can still be normalized by the existing fixture
  loader.
- Add tests for URL construction, output path generation, fake fetch writes, and
  fixture normalization.
- Update README, `project_context.md`, `implementation_log.md`, and relevant
  production docs.

## Boundaries

- Do not continue into frontend, LangGraph, auth, deployment, CI/CD, or cloud
  work.
- Do not run paid APIs, read credentials, deploy, or modify git history.
- Do not make live public API calls in tests.
- Do not make live public API calls unless Scott explicitly approves or the
  command is run with `--allow-network`.
- If network access fails once, document the blocker and stop. Do not retry in a
  loop.

## External Dependency Gate

Before using networked public APIs, make the URL and output path visible first.

If live network validation is needed, ask directly:

```text
I need to call <source API> once to validate <specific fixture>.
Do you want to allow that now, or should I keep it as a dry-run plan?
```

## Done Means

- Phase 4 deliverables exist.
- `make validate` passes without live network.
- Docs explain how to perform an approved live fetch later.
- Stop and wait for approval before starting Phase 5.

