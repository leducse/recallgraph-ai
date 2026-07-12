from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from math import ceil
from statistics import mean
from time import perf_counter
from typing import Any, Protocol, Sequence


PERFORMANCE_SCHEMA_VERSION = "recallgraph.performance.v1"


class QueryWorkflow(Protocol):
    def ask(
        self,
        question: str,
        top_k: int = 5,
        source_filters: list[str] | None = None,
    ) -> Any:
        ...


@dataclass(frozen=True)
class PerformanceBudget:
    name: str
    max_p95_ms: float
    max_mean_ms: float
    min_success_rate: float


@dataclass(frozen=True)
class BenchmarkCase:
    name: str
    question: str
    top_k: int = 5
    source_filters: list[str] | None = None


@dataclass(frozen=True)
class BenchmarkResult:
    case_name: str
    iterations: int
    success_count: int
    error_count: int
    mean_ms: float
    p50_ms: float
    p95_ms: float
    max_ms: float
    success_rate: float
    passed: bool
    notes: list[str]


@dataclass(frozen=True)
class PerformanceReport:
    schema_version: str
    generated_at: str
    runtime: dict[str, Any]
    budget: PerformanceBudget
    results: list[BenchmarkResult]
    summary: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "generated_at": self.generated_at,
            "runtime": self.runtime,
            "budget": asdict(self.budget),
            "results": [asdict(result) for result in self.results],
            "summary": self.summary,
        }


DEFAULT_QUERY_PERFORMANCE_BUDGET = PerformanceBudget(
    name="local_query_workflow",
    max_p95_ms=250.0,
    max_mean_ms=100.0,
    min_success_rate=1.0,
)


def default_benchmark_cases() -> list[BenchmarkCase]:
    return [
        BenchmarkCase(
            name="fire_burn_risk",
            question="Which recalled products show fire or burn risk, and what evidence supports that?",
        ),
        BenchmarkCase(
            name="allergen_recall",
            question="Which food recalls involve undeclared allergens?",
            source_filters=["openfda_food"],
        ),
        BenchmarkCase(
            name="device_battery_failure",
            question="Which device or vehicle records mention battery failure or malfunction?",
        ),
    ]


def measure_query_workflow(
    workflow: QueryWorkflow,
    cases: Sequence[BenchmarkCase] | None = None,
    iterations: int = 5,
    budget: PerformanceBudget = DEFAULT_QUERY_PERFORMANCE_BUDGET,
) -> PerformanceReport:
    if iterations < 1:
        raise ValueError("iterations must be at least 1")

    benchmark_cases = list(cases or default_benchmark_cases())
    results: list[BenchmarkResult] = []
    for case in benchmark_cases:
        durations_ms: list[float] = []
        success_count = 0
        error_count = 0
        notes: list[str] = []
        for _iteration in range(iterations):
            started = perf_counter()
            try:
                brief = workflow.ask(
                    case.question,
                    top_k=case.top_k,
                    source_filters=case.source_filters,
                )
                elapsed_ms = (perf_counter() - started) * 1000
                durations_ms.append(elapsed_ms)
                if _is_successful_brief(brief):
                    success_count += 1
                else:
                    error_count += 1
                    notes.append("workflow returned an incomplete brief")
            except Exception as exc:  # pragma: no cover - exercised through callers.
                error_count += 1
                notes.append(f"{type(exc).__name__}: {exc}")

        results.append(
            summarize_benchmark_case(
                case_name=case.name,
                durations_ms=durations_ms,
                iterations=iterations,
                success_count=success_count,
                error_count=error_count,
                budget=budget,
                notes=notes,
            )
        )

    return PerformanceReport(
        schema_version=PERFORMANCE_SCHEMA_VERSION,
        generated_at=datetime.now(timezone.utc).isoformat(),
        runtime={
            "name": "deterministic-local",
            "case_count": len(benchmark_cases),
            "iterations_per_case": iterations,
            "dependency_mode": "stdlib-only",
        },
        budget=budget,
        results=results,
        summary=_summarize_report(results),
    )


def summarize_benchmark_case(
    case_name: str,
    durations_ms: Sequence[float],
    iterations: int,
    success_count: int,
    error_count: int,
    budget: PerformanceBudget,
    notes: Sequence[str] = (),
) -> BenchmarkResult:
    mean_ms = _round_ms(mean(durations_ms)) if durations_ms else 0.0
    p50_ms = _round_ms(percentile_nearest_rank(durations_ms, 50)) if durations_ms else 0.0
    p95_ms = _round_ms(percentile_nearest_rank(durations_ms, 95)) if durations_ms else 0.0
    max_ms = _round_ms(max(durations_ms)) if durations_ms else 0.0
    success_rate = round(success_count / iterations, 4) if iterations else 0.0

    result_notes = list(notes)
    if error_count:
        result_notes.append(f"{error_count} iteration(s) errored")
    if success_rate < budget.min_success_rate:
        result_notes.append(
            f"success_rate {success_rate} below budget {budget.min_success_rate}"
        )
    if p95_ms > budget.max_p95_ms:
        result_notes.append(f"p95_ms {p95_ms} above budget {budget.max_p95_ms}")
    if mean_ms > budget.max_mean_ms:
        result_notes.append(f"mean_ms {mean_ms} above budget {budget.max_mean_ms}")

    passed = (
        error_count == 0
        and success_rate >= budget.min_success_rate
        and p95_ms <= budget.max_p95_ms
        and mean_ms <= budget.max_mean_ms
    )
    return BenchmarkResult(
        case_name=case_name,
        iterations=iterations,
        success_count=success_count,
        error_count=error_count,
        mean_ms=mean_ms,
        p50_ms=p50_ms,
        p95_ms=p95_ms,
        max_ms=max_ms,
        success_rate=success_rate,
        passed=passed,
        notes=result_notes,
    )


def percentile_nearest_rank(values: Sequence[float], percentile: int) -> float:
    if not values:
        raise ValueError("values must not be empty")
    if percentile < 1 or percentile > 100:
        raise ValueError("percentile must be between 1 and 100")

    ordered = sorted(values)
    rank = ceil((percentile / 100) * len(ordered))
    return ordered[max(rank - 1, 0)]


def _summarize_report(results: Sequence[BenchmarkResult]) -> dict[str, Any]:
    total_iterations = sum(result.iterations for result in results)
    total_successes = sum(result.success_count for result in results)
    return {
        "passed": all(result.passed for result in results),
        "case_count": len(results),
        "total_iterations": total_iterations,
        "success_rate": round(total_successes / total_iterations, 4) if total_iterations else 0.0,
        "max_p95_ms": max((result.p95_ms for result in results), default=0.0),
        "mean_ms": _round_ms(mean(result.mean_ms for result in results)) if results else 0.0,
        "failing_cases": [result.case_name for result in results if not result.passed],
    }


def _is_successful_brief(brief: Any) -> bool:
    return bool(
        getattr(brief, "question", "")
        and getattr(brief, "answer", "")
        and getattr(brief, "severity", "")
        and getattr(brief, "trace", None) is not None
    )


def _round_ms(value: float) -> float:
    return round(value, 3)
