from __future__ import annotations

import json
from pathlib import Path

from recallgraph_ai.agents.orchestrator import RecallGraphWorkflow
from recallgraph_ai.models import EvalCase, EvalResult, EvalSummary
from recallgraph_ai.retrieval.index import tokenize


def load_eval_cases(path: Path) -> list[EvalCase]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [EvalCase(**item) for item in payload["cases"]]


def run_eval_suite(
    workflow: RecallGraphWorkflow,
    cases: list[EvalCase],
    suite: str = "sample-risk-qa",
) -> EvalSummary:
    results = [evaluate_case(workflow, case) for case in cases]
    passed = sum(1 for result in results if result.passed)
    failed = len(results) - passed
    mean_term_coverage = _mean(result.expected_term_coverage for result in results)
    mean_source_coverage = _mean(result.source_coverage for result in results)
    return EvalSummary(
        suite=suite,
        case_count=len(results),
        passed=passed,
        failed=failed,
        mean_expected_term_coverage=round(mean_term_coverage, 3),
        mean_source_coverage=round(mean_source_coverage, 3),
        results=results,
    )


def evaluate_case(workflow: RecallGraphWorkflow, case: EvalCase) -> EvalResult:
    brief = workflow.ask(case.question, top_k=max(case.min_citations, 5))
    answer_blob = " ".join(
        [
            brief.answer,
            *(citation.text for citation in brief.citations),
            *(citation.title for citation in brief.citations),
        ]
    ).lower()
    expected_terms = set(tokenize(" ".join(case.expected_terms)))
    present_terms = {term for term in expected_terms if term in answer_blob}
    term_coverage = len(present_terms) / max(len(expected_terms), 1)

    expected_sources = set(case.expected_sources)
    observed_sources = {citation.source for citation in brief.citations}
    source_coverage = len(expected_sources & observed_sources) / max(len(expected_sources), 1)

    citation_ok = len(brief.citations) >= case.min_citations
    passed = term_coverage >= 0.6 and source_coverage >= 1.0 and citation_ok
    notes = (
        f"present_terms={sorted(present_terms)}; "
        f"observed_sources={sorted(observed_sources)}; "
        f"citations={len(brief.citations)}"
    )
    return EvalResult(
        case_id=case.case_id,
        passed=passed,
        expected_term_coverage=round(term_coverage, 3),
        source_coverage=round(source_coverage, 3),
        citation_count=len(brief.citations),
        notes=notes,
    )


def _mean(values) -> float:
    values = list(values)
    if not values:
        return 0.0
    return sum(values) / len(values)

