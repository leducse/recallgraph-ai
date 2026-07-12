import json
from pathlib import Path
import tempfile
import unittest

from recallgraph_ai.ingestion.fetcher import (
    SourceFetchBudget,
    SourceFetchPolicy,
    SourceFetchRule,
    build_fetch_plan,
    evaluate_fetch_budget,
    fetch_and_write_fixture,
    slugify,
)
from recallgraph_ai.ingestion.fixtures import load_source_fixture


class FakeHeaders:
    def get_content_charset(self):
        return "utf-8"


class FakeResponse:
    headers = FakeHeaders()

    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


class FetcherTests(unittest.TestCase):
    def test_slugify(self) -> None:
        self.assertEqual(slugify("2025 Example Motors Atlas"), "2025-example-motors-atlas")

    def test_build_cpsc_plan(self) -> None:
        plan = build_fetch_plan(
            source="cpsc",
            fixture_root=Path("data/fixtures"),
            product_name="battery pack",
        )
        self.assertEqual(plan.source, "cpsc")
        self.assertIn("ProductName=battery+pack", plan.url)
        self.assertEqual(plan.output_path, Path("data/fixtures/cpsc/battery-pack.json"))

    def test_build_openfda_plan_bounds_limit(self) -> None:
        plan = build_fetch_plan(
            source="openfda_food",
            fixture_root=Path("data/fixtures"),
            search='recalling_firm:"North Valley Foods"',
            limit=500,
        )
        self.assertIn("limit=100", plan.url)
        self.assertEqual(plan.requested_units, 100)
        self.assertEqual(plan.policy_notes, ("limit capped at 100",))
        self.assertEqual(plan.output_path.parent, Path("data/fixtures/openfda_food"))

    def test_build_nhtsa_plan_requires_vehicle_fields(self) -> None:
        with self.assertRaises(ValueError):
            build_fetch_plan(source="nhtsa", fixture_root=Path("data/fixtures"), make="Example")

    def test_fake_fetch_writes_fixture_that_loader_normalizes(self) -> None:
        payload = {
            "results": [
                {
                    "recall_number": "DEMO-FDA-FOOD-9999",
                    "recalling_firm": "Fixture Foods",
                    "classification": "Class II",
                    "report_date": "20260101",
                    "product_description": "Fixture Granola",
                    "reason_for_recall": "Undeclared almond allergen.",
                    "status": "Ongoing",
                }
            ]
        }

        def opener(_request, timeout):
            return FakeResponse(payload)

        with tempfile.TemporaryDirectory() as tmpdir:
            plan = build_fetch_plan(
                source="openfda_food",
                fixture_root=Path(tmpdir),
                search="granola",
                output_name="fixture-foods",
            )
            written = fetch_and_write_fixture(plan, opener=opener)
            records = load_source_fixture(written, "openfda_food")

        record, raw = records[0]
        self.assertEqual(record.source, "openfda_food")
        self.assertEqual(record.source_id, "DEMO-FDA-FOOD-9999")
        self.assertEqual(raw["recall_number"], "DEMO-FDA-FOOD-9999")

    def test_fetch_budget_enforces_backoff_and_daily_budget(self) -> None:
        now = [1_000.0]

        def clock():
            return now[0]

        policy = SourceFetchPolicy({"openfda_food": SourceFetchRule(max_units_per_request=10, daily_budget_units=10, min_interval_seconds=30)})
        budget = SourceFetchBudget(now=clock)
        plan = build_fetch_plan(
            source="openfda_food",
            fixture_root=Path("data/fixtures"),
            search="granola",
            limit=5,
        )

        first = evaluate_fetch_budget(plan, budget=budget, policy=policy, consume=True)
        blocked_backoff = evaluate_fetch_budget(plan, budget=budget, policy=policy, consume=False)
        now[0] += 31
        blocked_budget = evaluate_fetch_budget(plan, budget=budget, policy=policy, consume=True)
        now[0] += 31
        exhausted = evaluate_fetch_budget(plan, budget=budget, policy=policy, consume=True)

        self.assertTrue(first.allowed)
        self.assertFalse(blocked_backoff.allowed)
        self.assertEqual(blocked_backoff.reason, "source_backoff_active")
        self.assertTrue(blocked_budget.allowed)
        self.assertFalse(exhausted.allowed)
        self.assertEqual(exhausted.reason, "daily_budget_exceeded")

    def test_fetch_budget_blocks_overlarge_request(self) -> None:
        policy = SourceFetchPolicy({"openfda_food": SourceFetchRule(max_units_per_request=5, daily_budget_units=100, min_interval_seconds=0)})
        plan = build_fetch_plan(
            source="openfda_food",
            fixture_root=Path("data/fixtures"),
            search="granola",
            limit=10,
        )

        decision = evaluate_fetch_budget(plan, budget=SourceFetchBudget(), policy=policy)

        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, "request_limit_exceeded")


if __name__ == "__main__":
    unittest.main()
