from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
from typing import Any, Sequence

from recallgraph_ai.retrieval.index import InMemoryHybridIndex


RETRIEVAL_SCHEMA_VERSION = "recallgraph.retrieval_eval.v1"


@dataclass(frozen=True)
class RetrievalEvalCase:
    case_id: str
    query: str
    expected_record_ids: list[str]
    source_filters: list[str] = field(default_factory=list)
    top_k: int = 5


@dataclass(frozen=True)
class RetrievalEvalResult:
    case_id: str
    passed: bool
    recall_at_k: float
    reciprocal_rank: float
    first_relevant_rank: int | None
    expected_record_ids: list[str]
    retrieved_record_ids: list[str]
    missed_record_ids: list[str]
    notes: str


@dataclass(frozen=True)
class RetrievalGate:
    name: str
    threshold: float
    observed: float
    passed: bool


def default_retrieval_eval_path() -> Path:
    return Path(__file__).resolve().parents[3] / "data" / "sample" / "retrieval_cases.json"


def load_retrieval_eval_cases(path: Path) -> list[RetrievalEvalCase]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [RetrievalEvalCase(**item) for item in payload["cases"]]


def run_retrieval_eval_suite(
    index: InMemoryHybridIndex,
    cases: Sequence[RetrievalEvalCase],
    suite: str = "sample-retrieval-qa",
    min_mean_recall_at_k: float = 1.0,
    min_mean_reciprocal_rank: float = 1.0,
) -> dict[str, Any]:
    results = [evaluate_retrieval_case(index, case) for case in cases]
    passed = sum(1 for result in results if result.passed)
    failed = len(results) - passed
    mean_recall = _round_metric(_mean(result.recall_at_k for result in results))
    mean_mrr = _round_metric(_mean(result.reciprocal_rank for result in results))
    gates = [
        RetrievalGate(
            name="all_cases_pass",
            threshold=1.0,
            observed=1.0 if failed == 0 else 0.0,
            passed=failed == 0,
        ),
        RetrievalGate(
            name="mean_recall_at_k",
            threshold=min_mean_recall_at_k,
            observed=mean_recall,
            passed=mean_recall >= min_mean_recall_at_k,
        ),
        RetrievalGate(
            name="mean_reciprocal_rank",
            threshold=min_mean_reciprocal_rank,
            observed=mean_mrr,
            passed=mean_mrr >= min_mean_reciprocal_rank,
        ),
    ]
    return {
        "schema_version": RETRIEVAL_SCHEMA_VERSION,
        "suite": suite,
        "gate_status": "pass" if all(gate.passed for gate in gates) else "fail",
        "case_count": len(results),
        "passed": passed,
        "failed": failed,
        "metrics": {
            "mean_recall_at_k": mean_recall,
            "mean_reciprocal_rank": mean_mrr,
        },
        "gates": [asdict(gate) for gate in gates],
        "cases": [asdict(result) for result in results],
        "production_notes": [
            "This gate measures retrieval ranking before answer generation.",
            "Docker pgvector parity is covered by the explicit make pgvector-parity target.",
            "Future suites should add larger labeled corpora, recall@k by source, MRR by risk type, vector similarity parity, and reranker checks.",
            "CI should fail when gate_status is fail.",
        ],
    }


def evaluate_retrieval_case(
    index: InMemoryHybridIndex,
    case: RetrievalEvalCase,
) -> RetrievalEvalResult:
    hits = index.search(
        case.query,
        top_k=case.top_k,
        source_filters=case.source_filters,
    )
    retrieved_record_ids = [hit.chunk.record_id for hit in hits]
    expected = list(dict.fromkeys(case.expected_record_ids))
    retrieved_unique = list(dict.fromkeys(retrieved_record_ids))
    expected_set = set(expected)
    matched_expected = [record_id for record_id in expected if record_id in retrieved_unique]
    missed_record_ids = [record_id for record_id in expected if record_id not in retrieved_unique]
    recall_at_k = len(matched_expected) / max(len(expected), 1)
    first_rank = _first_relevant_rank(retrieved_record_ids, expected_set)
    reciprocal_rank = 0.0 if first_rank is None else 1 / first_rank
    passed = recall_at_k == 1.0 and reciprocal_rank == 1.0
    notes = (
        f"query={case.query!r}; "
        f"expected={expected}; "
        f"retrieved={retrieved_unique}; "
        f"first_relevant_rank={first_rank}"
    )
    return RetrievalEvalResult(
        case_id=case.case_id,
        passed=passed,
        recall_at_k=_round_metric(recall_at_k),
        reciprocal_rank=_round_metric(reciprocal_rank),
        first_relevant_rank=first_rank,
        expected_record_ids=expected,
        retrieved_record_ids=retrieved_unique,
        missed_record_ids=missed_record_ids,
        notes=notes,
    )


def _first_relevant_rank(
    retrieved_record_ids: Sequence[str],
    expected_record_ids: set[str],
) -> int | None:
    for index, record_id in enumerate(retrieved_record_ids, start=1):
        if record_id in expected_record_ids:
            return index
    return None


def _mean(values) -> float:
    values = list(values)
    if not values:
        return 0.0
    return sum(values) / len(values)


def _round_metric(value: float) -> float:
    return round(value, 3)
