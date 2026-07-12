from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Sequence

from recallgraph_ai.agents.orchestrator import HIGH_RISK_TERMS, MEDIUM_RISK_TERMS, RecallGraphWorkflow
from recallgraph_ai.models import EvalCase, RiskBrief
from recallgraph_ai.retrieval.index import tokenize


FAITHFULNESS_SCHEMA_VERSION = "recallgraph.faithfulness.v1"
CONTROLLED_RISK_TERMS = HIGH_RISK_TERMS | MEDIUM_RISK_TERMS
KNOWN_SOURCE_LABELS = {
    "cpsc",
    "nhtsa",
    "openfda_device",
    "openfda_drug",
    "openfda_food",
    "sec",
    "usda",
}


@dataclass(frozen=True)
class FaithfulnessCaseResult:
    case_id: str
    passed: bool
    citation_count: int
    trace_coverage: float
    unsupported_risk_terms: list[str]
    unlinked_source_mentions: list[str]
    notes: str


@dataclass(frozen=True)
class FaithfulnessGate:
    name: str
    threshold: float
    observed: float
    passed: bool


def run_faithfulness_suite(
    workflow: RecallGraphWorkflow,
    cases: Sequence[EvalCase],
    suite: str = "sample-risk-faithfulness",
    min_trace_coverage: float = 1.0,
) -> dict[str, Any]:
    results = [
        evaluate_brief_faithfulness(
            case_id=case.case_id,
            brief=workflow.ask(case.question, top_k=max(case.min_citations, 5)),
            min_trace_coverage=min_trace_coverage,
        )
        for case in cases
    ]
    passed = sum(1 for result in results if result.passed)
    failed = len(results) - passed
    unsupported_term_count = sum(len(result.unsupported_risk_terms) for result in results)
    unlinked_source_count = sum(len(result.unlinked_source_mentions) for result in results)
    mean_trace_coverage = _mean(result.trace_coverage for result in results)
    gates = [
        FaithfulnessGate(
            name="all_cases_faithful",
            threshold=1.0,
            observed=1.0 if failed == 0 else 0.0,
            passed=failed == 0,
        ),
        FaithfulnessGate(
            name="no_unsupported_risk_terms",
            threshold=0.0,
            observed=float(unsupported_term_count),
            passed=unsupported_term_count == 0,
        ),
        FaithfulnessGate(
            name="no_unlinked_source_mentions",
            threshold=0.0,
            observed=float(unlinked_source_count),
            passed=unlinked_source_count == 0,
        ),
        FaithfulnessGate(
            name="mean_trace_coverage",
            threshold=min_trace_coverage,
            observed=round(mean_trace_coverage, 3),
            passed=mean_trace_coverage >= min_trace_coverage,
        ),
    ]
    return {
        "schema_version": FAITHFULNESS_SCHEMA_VERSION,
        "suite": suite,
        "gate_status": "pass" if all(gate.passed for gate in gates) else "fail",
        "case_count": len(results),
        "passed": passed,
        "failed": failed,
        "metrics": {
            "unsupported_risk_term_count": unsupported_term_count,
            "unlinked_source_mention_count": unlinked_source_count,
            "mean_trace_coverage": round(mean_trace_coverage, 3),
        },
        "gates": [asdict(gate) for gate in gates],
        "cases": [asdict(result) for result in results],
        "production_notes": [
            "This gate is a deterministic citation-faithfulness baseline before LLM report writing.",
            "Future model-backed judges should compare answer claims against cited spans.",
            "CI should fail when gate_status is fail.",
        ],
    }


def evaluate_brief_faithfulness(
    case_id: str,
    brief: RiskBrief,
    min_trace_coverage: float = 1.0,
) -> FaithfulnessCaseResult:
    answer_lower = brief.answer.lower()
    citation_blob = _citation_blob(brief)
    citation_tokens = set(tokenize(citation_blob))
    answer_risk_terms = sorted(set(tokenize(brief.answer)) & CONTROLLED_RISK_TERMS)
    unsupported_risk_terms = [
        term for term in answer_risk_terms if term not in citation_tokens
    ]
    unlinked_source_mentions = _unlinked_source_mentions(answer_lower, brief)
    trace_coverage = _citation_trace_coverage(brief)
    no_evidence_answer = "no grounded evidence matched" in answer_lower
    has_required_citations = bool(brief.citations) or no_evidence_answer
    passed = (
        has_required_citations
        and not unsupported_risk_terms
        and not unlinked_source_mentions
        and trace_coverage >= min_trace_coverage
    )
    notes = (
        f"citations={len(brief.citations)}; "
        f"unsupported_risk_terms={unsupported_risk_terms}; "
        f"unlinked_sources={unlinked_source_mentions}; "
        f"trace_coverage={trace_coverage}"
    )
    if not has_required_citations:
        notes += "; answer makes claims without citations"
    return FaithfulnessCaseResult(
        case_id=case_id,
        passed=passed,
        citation_count=len(brief.citations),
        trace_coverage=trace_coverage,
        unsupported_risk_terms=unsupported_risk_terms,
        unlinked_source_mentions=unlinked_source_mentions,
        notes=notes,
    )


def _citation_blob(brief: RiskBrief) -> str:
    return " ".join(
        " ".join([citation.source, citation.record_id, citation.title, citation.text])
        for citation in brief.citations
    ).lower()


def _unlinked_source_mentions(answer_lower: str, brief: RiskBrief) -> list[str]:
    citation_sources = {citation.source for citation in brief.citations}
    return sorted(
        source
        for source in KNOWN_SOURCE_LABELS
        if source in answer_lower and source not in citation_sources
    )


def _citation_trace_coverage(brief: RiskBrief) -> float:
    if not brief.citations:
        return 1.0 if "no grounded evidence matched" in brief.answer.lower() else 0.0
    evidence_ids = {
        evidence_id
        for trace_step in brief.trace
        for evidence_id in trace_step.evidence_ids
    }
    covered = 0
    for citation in brief.citations:
        if any(
            candidate in evidence_id
            for evidence_id in evidence_ids
            for candidate in (
                citation.record_id,
                f"{citation.source}:{citation.record_id}",
            )
        ):
            covered += 1
    return round(covered / len(brief.citations), 3)


def _mean(values) -> float:
    values = list(values)
    if not values:
        return 0.0
    return sum(values) / len(values)
