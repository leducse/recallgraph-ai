# Phase 8 Goal: CI Validation Readiness

## Bounded Objective

Add a dependency-free CI validation path so the portfolio project has a
reproducible quality gate for tests, evals, trace exports, API contracts,
storage smoke tests, fixture smoke tests, fetch dry-runs, and migration static
checks.

## Must Build Now

- A GitHub Actions workflow that runs the existing `make validate` target.
- A local workflow guard that checks the CI file does not introduce secrets,
  deploys, Docker live migration, optional dependency installs, or live public
  API calls.
- Unit tests proving the workflow points at the dependency-free validation path.
- Documentation explaining what CI validates now and what remains deferred.

## Must Not Build In This Phase

- Do not push to GitHub or mutate a remote repository.
- Do not run GitHub Actions remotely.
- Do not add deployment jobs.
- Do not install optional API, agent, observability, or database dependencies.
- Do not add live Docker, cloud, model-provider, or public API calls to CI.

## Validation

```bash
make validate
python3 scripts/validate_ci_workflow.py
```

## Done State

Phase 8 is done when:

- `.github/workflows/validate.yml` runs `make validate`.
- `scripts/validate_ci_workflow.py` rejects live or secret-bearing CI behavior.
- `make validate` includes the CI config smoke check.
- Documentation records the CI/CD production-stack decision and deferred work.
