# Phase 3 Goal: Postgres Storage Readiness

This document records the bounded goal used for Phase 3 so future runs do not
expand into unrelated layers.

## Scope

Complete only Postgres storage readiness for RecallGraph AI.

## Deliverables

- Inspect current project state first.
- Add or refine the Postgres/pgvector migration path.
- Add a Postgres repository adapter or clearly documented adapter skeleton if
  the database cannot run locally.
- Add tests that validate SQL and parameter mapping without requiring live
  Docker.
- Update README, `project_context.md`, `implementation_log.md`, and
  `storage_design.md` so Scott can explain what was built.
- Run the strongest available local validation.

## Boundaries

- Do not continue into frontend, LangGraph, live API fetching, auth, deployment,
  CI/CD, or cloud work.
- Do not run paid APIs, read credentials, deploy, or modify git history.
- Do not start Docker, a database server, browser, dev server, or cloud emulator
  without asking first.
- If Docker is unavailable, ask Scott before retrying. Do not retry more than
  once without his response.
- If validation fails twice for the same underlying reason, stop and report the
  blocker.

## External Dependency Gate

Before using local external services or apps such as Docker Desktop, a database
server, browser, dev server, or cloud emulator, check availability once with a
cheap read-only command.

If the service is unavailable, stop and ask directly:

```text
I need you to open/start <service> so I can validate <specific deliverable>.
Do you want to do that now, or should I skip that validation and document it?
```

If Scott says skip, document the skipped validation and continue only with
checks that do not require that service.

## Done Means

- Phase 3 deliverables exist.
- Validation results are reported.
- Docs explain what changed and what the next phase should be.
- Stop and wait for approval before starting Phase 4.

