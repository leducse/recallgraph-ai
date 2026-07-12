# GitHub Publish Checklist

Use this checklist when turning the local RecallGraph AI package into a public
portfolio repository.

## Pre-Publish Gate

```bash
cd /Users/scottleduc/Projects/portfolio/recallgraph-ai
make validate
```

Expected current result:

- 85 tests pass.
- 2 optional-dependency tests skip when FastAPI/LangGraph are not installed.
- Retrieval, answer, faithfulness, readiness, recovery, audit, backfill,
  migration-static, CI-config, and portfolio-bundle gates pass.

## Repository Shape

Keep these files in the public repository:

- `README.md`
- `pyproject.toml`
- `Makefile`
- `.github/workflows/validate.yml`
- `src/`
- `tests/`
- `scripts/`
- `data/sample/`
- `data/fixtures/`
- `db/migrations/`
- `docs/`

Keep these generated/local paths out of git:

- `outputs/`
- `data/local/`
- `.venv/`
- `__pycache__/`
- `.pytest_cache/`
- build artifacts and local environment files

## Suggested GitHub Commands

Run only after reviewing the public files and choosing the final repository
visibility.

```bash
git init
git add .
git status --short
git commit -m "Package RecallGraph AI portfolio project"
```

After creating a GitHub repository named `recallgraph-ai`, add the remote and
push:

```bash
git remote add origin https://github.com/leducse/recallgraph-ai.git
git branch -M main
git push -u origin main
```

## Public Claims To Keep

- This is a portfolio-grade local AI engineering baseline.
- The default demo requires no credentials, paid model APIs, cloud resources, or
  live network calls.
- `make validate` is the canonical local quality gate.
- Production readiness remains false until hosted auth, tenancy, RLS, secrets,
  observability, and source-completeness controls are added.

## Public Claims To Avoid

- Do not claim official recall completeness.
- Do not claim production safety-alert coverage.
- Do not claim live model performance or provider-specific benchmarks.
- Do not publish generated outputs as source-of-truth evidence unless they were
  regenerated from the committed code.

## Optional Release Enhancements

- Add a license after choosing the public reuse terms.
- Add screenshots from the local workbench after browser verification.
- Add a short repository description: `Production-style RAG, agents, evals, and
  LLMOps over public product-safety recall data.`
- Add topics: `rag`, `llmops`, `ai-agents`, `evaluation`, `pgvector`,
  `product-safety`, `portfolio`.
