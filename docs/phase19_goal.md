# Phase 19 Goal: Retrieval Quality Evaluation

## Scope

Add a dependency-free retrieval quality gate so RecallGraph AI can measure
whether expected records are ranked before answer generation.

## What Exists Now

- Local hybrid retrieval index.
- Expected-term/source answer evals.
- Citation faithfulness gates.
- Trace, performance, security, source-health, and portfolio bundle artifacts.

## Build Now

- Labeled retrieval cases in `data/sample/retrieval_cases.json`.
- `recallgraph_ai.evaluation.retrieval` for recall@k, reciprocal rank, first
  relevant rank, and missed-record reporting.
- `retrieval-report` CLI command.
- `scripts/validate_retrieval_report.py` guard.
- `make retrieval-smoke` included in `make validate`.
- Portfolio bundle artifact `retrieval_report.json`.
- Workbench summary of retrieval gates and cases.
- Tests for passing sample retrieval cases and a deliberate missed-record case.

## Defer

- Large human-labeled retrieval corpus.
- Retrieval recall by source and risk type over live public data.
- vector-similarity parity and explain-plan checks after embeddings exist.
- Embedding model comparisons.
- Reranker experiments.

## Validation

```bash
PYTHONPATH=src python3 -m unittest tests.test_retrieval_eval
PYTHONPATH=src python3 -m recallgraph_ai retrieval-report
PYTHONPATH=src python3 scripts/validate_retrieval_report.py
make validate
```

## Done State

The default validation path fails when the local retrieval index does not return
the expected record at rank 1 for the labeled sample retrieval suite.
