from pathlib import Path
import sqlite3
import tempfile
import unittest

from recallgraph_ai.ingestion.backfill import (
    BACKFILL_SCHEMA_VERSION,
    run_local_backfill_drill,
)


ROOT = Path(__file__).resolve().parents[1]


class BackfillDrillTests(unittest.TestCase):
    def test_local_backfill_drill_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            db_path = tmp / "backfill.sqlite"
            report = run_local_backfill_drill(
                fixture_root=ROOT / "data" / "fixtures",
                db_path=db_path,
                report_path=tmp / "backfill_report.json",
            )

            conn = sqlite3.connect(db_path)
            try:
                ingestion_run_count = conn.execute("SELECT COUNT(*) FROM ingestion_runs").fetchone()[0]
            finally:
                conn.close()

        self.assertEqual(report["schema_version"], BACKFILL_SCHEMA_VERSION)
        self.assertEqual(report["gate_status"], "pass")
        self.assertEqual(report["attempts"][0]["stats_after"], report["attempts"][1]["stats_after"])
        self.assertEqual(report["attempts"][0]["stats_after"]["records"], 4)
        self.assertEqual(report["attempts"][0]["stats_after"]["chunks"], 8)
        self.assertEqual(report["attempts"][0]["stats_after"]["raw_payloads"], 4)
        self.assertEqual(ingestion_run_count, 2)

    def test_local_backfill_drill_covers_configured_sources(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            report = run_local_backfill_drill(
                fixture_root=ROOT / "data" / "fixtures",
                db_path=tmp / "backfill.sqlite",
            )

        self.assertEqual(
            sorted(report["attempts"][0]["source_counts"]),
            ["cpsc", "nhtsa", "openfda_device", "openfda_food"],
        )
        gate_status = {gate["name"]: gate["passed"] for gate in report["gates"]}
        self.assertTrue(gate_status["configured_sources_covered"])
        self.assertTrue(gate_status["idempotent_rerun"])


if __name__ == "__main__":
    unittest.main()
