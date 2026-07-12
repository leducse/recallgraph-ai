import unittest

from recallgraph_ai.models import AgentTraceStep, RiskBrief
from recallgraph_ai.ops.performance import (
    PERFORMANCE_SCHEMA_VERSION,
    BenchmarkCase,
    PerformanceBudget,
    measure_query_workflow,
    percentile_nearest_rank,
    summarize_benchmark_case,
)


class FakeWorkflow:
    def __init__(self) -> None:
        self.calls: list[tuple[str, int, list[str] | None]] = []

    def ask(
        self,
        question: str,
        top_k: int = 5,
        source_filters: list[str] | None = None,
    ) -> RiskBrief:
        self.calls.append((question, top_k, source_filters))
        return RiskBrief(
            question=question,
            answer="grounded answer",
            severity="medium",
            confidence=0.8,
            citations=[],
            trace=[AgentTraceStep(agent="fake", decision="returned")],
        )


class PerformanceTests(unittest.TestCase):
    def test_percentile_nearest_rank(self) -> None:
        self.assertEqual(percentile_nearest_rank([4, 1, 3, 2], 50), 2)
        self.assertEqual(percentile_nearest_rank([4, 1, 3, 2], 95), 4)

    def test_summarize_benchmark_case_marks_budget_failure(self) -> None:
        budget = PerformanceBudget(
            name="tight_budget",
            max_p95_ms=100,
            max_mean_ms=200,
            min_success_rate=1.0,
        )
        result = summarize_benchmark_case(
            case_name="slow_case",
            durations_ms=[10, 20, 300],
            iterations=3,
            success_count=3,
            error_count=0,
            budget=budget,
        )

        self.assertFalse(result.passed)
        self.assertEqual(result.p95_ms, 300)
        self.assertIn("p95_ms 300 above budget 100", result.notes)

    def test_measure_query_workflow_returns_report(self) -> None:
        workflow = FakeWorkflow()
        cases = [
            BenchmarkCase(
                name="filtered",
                question="Which recalls mention allergens?",
                top_k=3,
                source_filters=["openfda_food"],
            )
        ]
        budget = PerformanceBudget(
            name="generous_budget",
            max_p95_ms=1000,
            max_mean_ms=1000,
            min_success_rate=1.0,
        )

        report = measure_query_workflow(workflow, cases=cases, iterations=2, budget=budget)
        report_dict = report.to_dict()

        self.assertEqual(report.schema_version, PERFORMANCE_SCHEMA_VERSION)
        self.assertTrue(report.summary["passed"])
        self.assertEqual(report.summary["total_iterations"], 2)
        self.assertEqual(report_dict["runtime"]["dependency_mode"], "stdlib-only")
        self.assertEqual(
            workflow.calls,
            [
                ("Which recalls mention allergens?", 3, ["openfda_food"]),
                ("Which recalls mention allergens?", 3, ["openfda_food"]),
            ],
        )


if __name__ == "__main__":
    unittest.main()
