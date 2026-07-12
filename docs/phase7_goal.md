# Phase 7 Goal: LLMOps Trace And Eval Export Readiness

## Bounded Objective

Add dependency-free LLMOps artifacts that make the current RAG and agent
workflow measurable, debuggable, and CI-gateable before any paid model provider,
observability vendor, or orchestration runtime is introduced.

## Must Build Now

- A structured trace envelope for `RiskBrief` outputs.
- JSONL span export that can later map to OpenTelemetry-style pipelines.
- An evaluation gate report that turns `EvalSummary` into a pass/fail artifact.
- CLI smoke commands for trace export and eval report export.
- Unit tests proving the exported artifacts are stable and dependency-free.

## Must Not Build In This Phase

- Do not install OpenTelemetry, LangSmith, Ragas, DeepEval, or LangGraph.
- Do not call model-provider APIs.
- Do not start a dev server or Docker service.
- Do not make live public API calls.
- Do not claim production observability is complete.

## External Dependency Gate

Future integrations require explicit approval before dependency installation or
account/API-key setup:

```bash
python -m pip install opentelemetry-sdk
python -m pip install ragas deepeval
python -m pip install -e '.[agents]'
```

None of those commands were run during this phase.

## Validation

```bash
make validate
PYTHONPATH=src python3 -m recallgraph_ai trace-demo --format jsonl
PYTHONPATH=src python3 -m recallgraph_ai eval-report
```

## Done State

Phase 7 is done when:

- The demo risk brief exports a deterministic trace envelope.
- The trace JSONL contains one line per workflow/root span.
- The eval report produces explicit quality gates.
- `make validate` includes trace and eval-report smoke commands.
- Documentation explains what is real now versus deferred observability.
