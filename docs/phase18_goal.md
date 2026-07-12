# Phase 18 Goal: Citation Faithfulness Evaluation

## Scope

Add a dependency-free citation faithfulness gate so the project can prove that
generated risk briefs stay anchored to cited evidence and agent trace state.

## What Exists Now

- Deterministic multi-agent workflow.
- Offline eval harness for expected terms, source coverage, and citation count.
- Trace export, performance budget, security posture, and portfolio bundle.

## Build Now

- `recallgraph_ai.evaluation.faithfulness` for citation faithfulness checks.
- `faithfulness-report` CLI command.
- `scripts/validate_faithfulness_report.py` guard.
- `make faithfulness-smoke` included in `make validate`.
- Portfolio bundle artifact `faithfulness_report.json`.
- Workbench summary of faithfulness gates.
- Tests for passing sample cases and hallucination-like failures.

## Defer

- LLM-as-judge claim decomposition.
- Ragas, DeepEval, LangSmith, or other vendor-backed eval integrations.
- Human adjudication UI.
- Large sampled eval corpus from live public source ingestion.

## Validation

```bash
PYTHONPATH=src python3 -m unittest tests.test_faithfulness
PYTHONPATH=src python3 -m recallgraph_ai faithfulness-report
PYTHONPATH=src python3 scripts/validate_faithfulness_report.py
make validate
```

## Done State

The default validation path fails when generated answers include unsupported
controlled risk terms, mention an unlinked source, or cite records that are not
covered by the agent trace.
