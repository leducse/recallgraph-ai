from __future__ import annotations

import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from recallgraph_ai.ingestion.backfill import run_local_backfill_drill  # noqa: E402


def validate_backfill_drill(root: Path = ROOT) -> list[str]:
    report = run_local_backfill_drill(
        fixture_root=root / "data" / "fixtures",
        db_path=root / "data" / "local" / "backfill.sqlite",
        report_path=root / "outputs" / "backfill_report.json",
    )
    return [
        f"{gate['name']} failed: {gate['evidence']}"
        for gate in report["gates"]
        if not gate["passed"]
    ]


def main() -> None:
    report = run_local_backfill_drill(
        fixture_root=ROOT / "data" / "fixtures",
        db_path=ROOT / "data" / "local" / "backfill.sqlite",
        report_path=ROOT / "outputs" / "backfill_report.json",
    )
    print(json.dumps(report, indent=2))
    failures = [
        f"{gate['name']} failed: {gate['evidence']}"
        for gate in report["gates"]
        if not gate["passed"]
    ]
    if failures:
        raise SystemExit("; ".join(failures))


if __name__ == "__main__":
    main()
