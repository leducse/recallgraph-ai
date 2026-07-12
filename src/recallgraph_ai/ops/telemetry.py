from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Any

from recallgraph_ai.models import AgentTraceStep, EvalSummary, RiskBrief


TRACE_SCHEMA_VERSION = "recallgraph.trace.v1"
EVAL_SCHEMA_VERSION = "recallgraph.eval.v1"


@dataclass(frozen=True)
class QualityGate:
    name: str
    threshold: float
    observed: float
    passed: bool


def risk_brief_to_trace_envelope(
    brief: RiskBrief,
    request_id: str | None = None,
    service_name: str = "recallgraph-ai",
    environment: str = "local",
) -> dict[str, Any]:
    """Convert an agent answer into a portable trace envelope.

    The shape is dependency-free but intentionally close to an OpenTelemetry
    span export: stable trace/span ids, parent-child relationships, attributes,
    and quality metrics.
    """

    trace_id = _stable_id(f"{brief.question}|{brief.answer}", 32)
    root_span_id = _stable_id(f"{trace_id}|root", 16)
    spans = [
        _root_span(
            trace_id=trace_id,
            span_id=root_span_id,
            brief=brief,
            request_id=request_id,
            service_name=service_name,
            environment=environment,
        )
    ]
    parent_span_id = root_span_id
    for index, step in enumerate(brief.trace, start=1):
        span_id = _stable_id(f"{trace_id}|{index}|{step.agent}|{step.decision}", 16)
        spans.append(_agent_span(trace_id, span_id, parent_span_id, index, step))
        parent_span_id = span_id

    return {
        "schema_version": TRACE_SCHEMA_VERSION,
        "trace_id": trace_id,
        "request_id": request_id or f"local_{trace_id[:12]}",
        "service": {"name": service_name, "environment": environment},
        "workflow": {
            "name": "recallgraph_risk_brief",
            "runtime": "deterministic-local",
            "span_count": len(spans),
        },
        "quality": {
            "severity": brief.severity,
            "confidence": brief.confidence,
            "citation_count": len(brief.citations),
            "sources": sorted({citation.source for citation in brief.citations}),
            "answer_length": len(brief.answer),
            "has_citations": bool(brief.citations),
        },
        "model_usage": {
            "provider": "none",
            "model": "deterministic-baseline",
            "input_tokens": 0,
            "output_tokens": 0,
            "estimated_cost_usd": 0.0,
        },
        "spans": spans,
    }


def trace_envelope_to_jsonl(envelope: dict[str, Any]) -> str:
    lines = []
    base = {
        "schema_version": envelope["schema_version"],
        "trace_id": envelope["trace_id"],
        "request_id": envelope["request_id"],
        "service": envelope["service"],
    }
    for span in envelope["spans"]:
        lines.append(json.dumps({**base, "span": span}, sort_keys=True))
    return "\n".join(lines)


def eval_summary_to_gate_report(
    summary: EvalSummary,
    min_expected_term_coverage: float = 0.6,
    min_source_coverage: float = 1.0,
) -> dict[str, Any]:
    gates = [
        QualityGate(
            name="all_cases_pass",
            threshold=1.0,
            observed=1.0 if summary.failed == 0 else 0.0,
            passed=summary.failed == 0,
        ),
        QualityGate(
            name="mean_expected_term_coverage",
            threshold=min_expected_term_coverage,
            observed=summary.mean_expected_term_coverage,
            passed=summary.mean_expected_term_coverage >= min_expected_term_coverage,
        ),
        QualityGate(
            name="mean_source_coverage",
            threshold=min_source_coverage,
            observed=summary.mean_source_coverage,
            passed=summary.mean_source_coverage >= min_source_coverage,
        ),
    ]
    return {
        "schema_version": EVAL_SCHEMA_VERSION,
        "suite": summary.suite,
        "gate_status": "pass" if all(gate.passed for gate in gates) else "fail",
        "case_count": summary.case_count,
        "passed": summary.passed,
        "failed": summary.failed,
        "metrics": {
            "mean_expected_term_coverage": summary.mean_expected_term_coverage,
            "mean_source_coverage": summary.mean_source_coverage,
        },
        "gates": [asdict(gate) for gate in gates],
        "cases": [asdict(result) for result in summary.results],
        "production_notes": [
            "This local gate is a deterministic baseline before LLM calls.",
            "Citation faithfulness and latency are covered by separate local gates.",
            "Future gates should add retrieval recall@k, model-judge faithfulness, and cost.",
            "CI should fail when gate_status is fail.",
        ],
    }


def _root_span(
    trace_id: str,
    span_id: str,
    brief: RiskBrief,
    request_id: str | None,
    service_name: str,
    environment: str,
) -> dict[str, Any]:
    return {
        "trace_id": trace_id,
        "span_id": span_id,
        "parent_span_id": None,
        "name": "recallgraph.workflow",
        "kind": "internal",
        "status": "ok",
        "order": 0,
        "attributes": {
            "request_id": request_id or f"local_{trace_id[:12]}",
            "service.name": service_name,
            "deployment.environment": environment,
            "workflow.name": "recallgraph_risk_brief",
            "workflow.runtime": "deterministic-local",
            "question": brief.question,
            "severity": brief.severity,
            "confidence": brief.confidence,
            "citation_count": len(brief.citations),
        },
        "events": [
            {
                "name": "answer.generated",
                "attributes": {
                    "answer_length": len(brief.answer),
                    "sources": sorted({citation.source for citation in brief.citations}),
                },
            }
        ],
    }


def _agent_span(
    trace_id: str,
    span_id: str,
    parent_span_id: str,
    order: int,
    step: AgentTraceStep,
) -> dict[str, Any]:
    return {
        "trace_id": trace_id,
        "span_id": span_id,
        "parent_span_id": parent_span_id,
        "name": f"agent.{step.agent}",
        "kind": "internal",
        "status": "ok",
        "order": order,
        "attributes": {
            "agent.name": step.agent,
            "agent.decision": step.decision,
            "evidence_ids": list(step.evidence_ids),
            "notes": step.notes,
        },
        "events": [
            {
                "name": "agent.decision",
                "attributes": {
                    "decision": step.decision,
                    "evidence_count": len(step.evidence_ids),
                },
            }
        ],
    }


def _stable_id(value: str, length: int) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:length]
