# Phase 6 Goal: LangGraph Adapter Readiness

## Bounded Objective

Add a LangGraph-ready orchestration adapter without installing LangGraph,
starting servers, changing retrieval behavior, or adding LLM calls.

This phase exists so the project can show production-grade multi-agent
orchestration design while preserving the deterministic baseline that current
evals measure.

## Must Build Now

- A documented graph contract for the current agent workflow.
- A lazy optional LangGraph adapter that wraps the existing planner, retrieval,
  evidence verifier, risk scorer, and report writer nodes.
- A CLI smoke command that prints the graph contract without external
  dependencies.
- Tests that pass when LangGraph is not installed and make the install path
  explicit.
- Documentation explaining why LangGraph remains optional for this phase.

## Must Not Build In This Phase

- Do not install LangGraph or LangChain without explicit approval.
- Do not replace deterministic agents with model calls.
- Do not change retrieval ranking behavior.
- Do not add a frontend, cloud deploy, auth, or queue system.
- Do not run public API fetches or Docker validation.

## External Dependency Gate

LangGraph is an optional runtime dependency:

```bash
python -m pip install -e '.[agents]'
```

That install was not run during this phase. The adapter imports LangGraph lazily
and raises a clear error if the dependency is missing.

## Validation

Local validation for this phase should stay dependency-free:

```bash
make validate
PYTHONPATH=src python3 -m recallgraph_ai agent-graph
```

Optional validation after explicit dependency approval:

```bash
python -m pip install -e '.[agents]'
PYTHONPATH=src python3 -m unittest tests.test_langgraph_adapter
```

## Done State

Phase 6 is done when:

- The graph contract prints the expected node and edge sequence.
- Missing LangGraph dependency behavior is tested.
- The existing deterministic workflow still passes all evals.
- Documentation names the production validation required before LLM-backed
  agents are introduced.
