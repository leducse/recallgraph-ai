import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from recallgraph_ai.ops.availability import build_source_health_report


ROOT = Path(__file__).resolve().parents[1]


class AvailabilityTests(unittest.TestCase):
    def test_source_health_reports_cached_fixture_status(self) -> None:
        report = build_source_health_report(ROOT / "data" / "fixtures")
        by_name = {source.name: source for source in report.sources}
        self.assertEqual(report.source_count, 4)
        self.assertEqual(report.available_source_count, 4)
        self.assertEqual(report.ready_source_count, 4)
        self.assertEqual(report.missing_source_count, 0)
        self.assertEqual(report.status, "ok")
        self.assertEqual(by_name["cpsc"].records_indexed, 1)
        self.assertEqual(by_name["openfda_device"].status, "ready")
        self.assertFalse(report.degraded_mode)

    def test_source_health_marks_old_cached_fixture_as_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            fixture_dir = Path(tmpdir) / "cpsc"
            fixture_dir.mkdir(parents=True)
            fixture_path = fixture_dir / "old_recall.json"
            fixture_path.write_text(
                json.dumps(
                    {
                        "RecallID": "OLD-CPSC-1",
                        "Title": "Old fixture recall",
                        "RecallDate": "2024-01-01",
                        "Products": [{"Name": "Old Pack", "Category": "Battery"}],
                        "Hazards": [{"Name": "Fire"}],
                    }
                ),
                encoding="utf-8",
            )
            old_timestamp = datetime(2024, 1, 2, tzinfo=timezone.utc).timestamp()
            os.utime(fixture_path, (old_timestamp, old_timestamp))

            report = build_source_health_report(
                Path(tmpdir),
                now=datetime(2024, 2, 1, tzinfo=timezone.utc),
                stale_after_days=7,
            )
            cpsc = next(source for source in report.sources if source.name == "cpsc")
            self.assertEqual(cpsc.status, "stale")
            self.assertEqual(cpsc.records_indexed, 1)
            self.assertIn("older than 7 days", cpsc.reason)

    def test_source_health_marks_malformed_fixture_as_degraded(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            fixture_dir = Path(tmpdir) / "cpsc"
            fixture_dir.mkdir(parents=True)
            (fixture_dir / "broken.json").write_text("{not json", encoding="utf-8")

            report = build_source_health_report(Path(tmpdir))
            cpsc = next(source for source in report.sources if source.name == "cpsc")
            self.assertEqual(cpsc.status, "degraded")
            self.assertIn("fixture parse failed", cpsc.reason)


if __name__ == "__main__":
    unittest.main()
