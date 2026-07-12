from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from recallgraph_ai.agents.orchestrator import RecallGraphWorkflow
from recallgraph_ai.evaluation.faithfulness import run_faithfulness_suite
from recallgraph_ai.evaluation.harness import load_eval_cases, run_eval_suite
from recallgraph_ai.evaluation.retrieval import (
    default_retrieval_eval_path,
    load_retrieval_eval_cases,
    run_retrieval_eval_suite,
)
from recallgraph_ai.ingestion.pipeline import (
    default_eval_path,
    default_sample_path,
    load_sample_records,
    records_to_chunks,
)
from recallgraph_ai.ops.availability import build_source_health_report
from recallgraph_ai.ops.performance import measure_query_workflow
from recallgraph_ai.ops.telemetry import eval_summary_to_gate_report
from recallgraph_ai.retrieval.index import InMemoryHybridIndex
from recallgraph_ai.security.policy import build_security_posture_report


READINESS_SCHEMA_VERSION = "recallgraph.readiness.v1"


@dataclass(frozen=True)
class ReadinessGate:
    name: str
    category: str
    severity: str
    status: str
    evidence: str
    risk_if_failed: str
    source: str


def build_release_readiness_report(
    project_root: Path,
    sample_path: Path | None = None,
    eval_path: Path | None = None,
    retrieval_path: Path | None = None,
    fixture_root: Path | None = None,
    performance_iterations: int = 5,
) -> dict[str, Any]:
    sample = sample_path or default_sample_path()
    eval_cases_path = eval_path or default_eval_path()
    retrieval_cases_path = retrieval_path or default_retrieval_eval_path()
    fixtures = fixture_root or project_root / "data" / "fixtures"

    records = load_sample_records(sample)
    chunks = records_to_chunks(records)
    index = InMemoryHybridIndex(chunks)
    workflow = RecallGraphWorkflow(index)

    eval_cases = load_eval_cases(eval_cases_path)
    eval_summary = run_eval_suite(workflow, eval_cases)
    eval_report = eval_summary_to_gate_report(eval_summary)
    faithfulness_report = run_faithfulness_suite(workflow, eval_cases)
    retrieval_cases = load_retrieval_eval_cases(retrieval_cases_path)
    retrieval_report = run_retrieval_eval_suite(index, retrieval_cases)
    performance_report = measure_query_workflow(
        workflow,
        iterations=performance_iterations,
    )
    source_health = build_source_health_report(fixture_root=fixtures)
    security_report = build_security_posture_report(project_root)

    gates = [
        _retrieval_gate(retrieval_report),
        _answer_eval_gate(eval_report),
        _faithfulness_gate(faithfulness_report),
        _performance_gate(performance_report.to_dict()),
        _security_boundary_gate(security_report),
        _source_health_gate(source_health.to_dict()),
        _hosted_security_gap_gate(security_report),
    ]
    summary = summarize_readiness_gates(gates)
    return {
        "schema_version": READINESS_SCHEMA_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "project": "RecallGraph AI",
        "mode": "portfolio_with_productionization_patterns",
        "release_class": "local_portfolio_demo",
        "local_demo_ready": summary["required_failed"] == 0,
        "production_ready": False,
        "summary": summary,
        "gates": [asdict(gate) for gate in gates],
        "component_metrics": {
            "retrieval": retrieval_report["metrics"],
            "answer_eval": eval_report["metrics"],
            "faithfulness": faithfulness_report["metrics"],
            "performance": performance_report.summary,
            "source_health": {
                "status": source_health.status,
                "ready_source_count": source_health.ready_source_count,
                "source_count": source_health.source_count,
                "missing_source_count": source_health.missing_source_count,
            },
            "security": {
                "production_ready": security_report["production_ready"],
                "secret_finding_count": security_report["secret_scan"]["finding_count"],
            },
        },
        "deferred_production_gaps": security_report["open_gaps"]
        + [
            "Hosted deployment, auth, RLS, hosted audit sink, hosted backup restore drills, and external observability are not part of the local demo readiness gate.",
            "Source-health is advisory for the local demo; production source completeness should be enforced by live ingestion SLOs before hosted use.",
        ],
    }


def summarize_readiness_gates(gates: list[ReadinessGate]) -> dict[str, Any]:
    required = [gate for gate in gates if gate.severity == "required"]
    advisory = [gate for gate in gates if gate.severity == "advisory"]
    deferred = [gate for gate in gates if gate.severity == "deferred"]
    failed_required = [gate.name for gate in required if gate.status != "pass"]
    warning_advisory = [gate.name for gate in advisory if gate.status != "pass"]
    return {
        "required_count": len(required),
        "required_passed": len(required) - len(failed_required),
        "required_failed": len(failed_required),
        "advisory_count": len(advisory),
        "advisory_warnings": len(warning_advisory),
        "deferred_count": len(deferred),
        "failed_required_gates": failed_required,
        "warning_advisory_gates": warning_advisory,
    }


def _retrieval_gate(report: dict[str, Any]) -> ReadinessGate:
    return ReadinessGate(
        name="retrieval_quality",
        category="llm_eval",
        severity="required",
        status=report["gate_status"],
        evidence=(
            f"mean_recall_at_k={report['metrics']['mean_recall_at_k']}; "
            f"mean_reciprocal_rank={report['metrics']['mean_reciprocal_rank']}; "
            f"cases={report['case_count']}"
        ),
        risk_if_failed="The answer pipeline may not receive the right evidence.",
        source="retrieval-report",
    )


def _answer_eval_gate(report: dict[str, Any]) -> ReadinessGate:
    return ReadinessGate(
        name="answer_quality",
        category="llm_eval",
        severity="required",
        status=report["gate_status"],
        evidence=(
            f"mean_expected_term_coverage={report['metrics']['mean_expected_term_coverage']}; "
            f"mean_source_coverage={report['metrics']['mean_source_coverage']}; "
            f"cases={report['case_count']}"
        ),
        risk_if_failed="Generated briefs may omit expected evidence or cite the wrong source.",
        source="eval-report",
    )


def _faithfulness_gate(report: dict[str, Any]) -> ReadinessGate:
    return ReadinessGate(
        name="citation_faithfulness",
        category="llm_eval",
        severity="required",
        status=report["gate_status"],
        evidence=(
            f"unsupported_risk_terms={report['metrics']['unsupported_risk_term_count']}; "
            f"unlinked_source_mentions={report['metrics']['unlinked_source_mention_count']}; "
            f"mean_trace_coverage={report['metrics']['mean_trace_coverage']}"
        ),
        risk_if_failed="Answers may introduce unsupported claims or citations not grounded in the trace.",
        source="faithfulness-report",
    )


def _performance_gate(report: dict[str, Any]) -> ReadinessGate:
    summary = report["summary"]
    return ReadinessGate(
        name="performance_budget",
        category="llmops",
        severity="required",
        status="pass" if summary["passed"] else "fail",
        evidence=(
            f"max_p95_ms={summary['max_p95_ms']}; "
            f"mean_ms={summary['mean_ms']}; "
            f"success_rate={summary['success_rate']}"
        ),
        risk_if_failed="The local workflow may be too slow or unstable for repeatable review.",
        source="perf-report",
    )


def _security_boundary_gate(report: dict[str, Any]) -> ReadinessGate:
    required_controls = {
        "credential_free_default",
        "public_data_only",
        "explicit_external_action_gates",
        "input_validation_and_output_escaping",
    }
    control_status = {
        control["name"]: control["status"]
        for control in report["controls"]
    }
    failing = sorted(
        name for name in required_controls if control_status.get(name) != "pass"
    )
    secret_findings = report["secret_scan"]["finding_count"]
    status = "pass" if not failing and secret_findings == 0 else "fail"
    return ReadinessGate(
        name="local_security_boundary",
        category="security",
        severity="required",
        status=status,
        evidence=f"secret_findings={secret_findings}; failing_required_controls={failing}",
        risk_if_failed="The portfolio demo may leak credentials or misrepresent its data boundary.",
        source="security-report",
    )


def _source_health_gate(report: dict[str, Any]) -> ReadinessGate:
    status = "pass" if report["status"] == "ok" else "warn"
    return ReadinessGate(
        name="source_fixture_health",
        category="availability",
        severity="advisory",
        status=status,
        evidence=(
            f"status={report['status']}; "
            f"ready={report['ready_source_count']}/{report['source_count']}; "
            f"missing={report['missing_source_count']}; stale={report['stale_source_count']}"
        ),
        risk_if_failed="Source fixtures may be stale, missing, or degraded, limiting demo coverage.",
        source="source-health",
    )


def _hosted_security_gap_gate(report: dict[str, Any]) -> ReadinessGate:
    return ReadinessGate(
        name="hosted_security_controls",
        category="security",
        severity="deferred",
        status="deferred",
        evidence=f"production_ready={report['production_ready']}; open_gaps={len(report['open_gaps'])}",
        risk_if_failed="A hosted multi-user version would need auth, RLS, hosted audit storage, dependency scans, and secret rotation.",
        source="security-report",
    )
