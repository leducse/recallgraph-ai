from __future__ import annotations

import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from recallgraph_ai.cli import build_demo_workflow  # noqa: E402
from recallgraph_ai.ops.performance import measure_query_workflow  # noqa: E402


def validate_performance_budget(root: Path = ROOT, iterations: int = 5) -> list[str]:
    workflow = build_demo_workflow(root / "data" / "sample" / "recalls.json")
    report = measure_query_workflow(workflow=workflow, iterations=iterations)
    failures = []
    if not report.summary["passed"]:
        failures.append(f"performance budget failed for {report.summary['failing_cases']}")
    return failures


def main() -> None:
    workflow = build_demo_workflow(ROOT / "data" / "sample" / "recalls.json")
    report = measure_query_workflow(workflow=workflow, iterations=5)
    print(json.dumps(report.to_dict(), indent=2))
    if not report.summary["passed"]:
        raise SystemExit("Performance budget failed")


if __name__ == "__main__":
    main()
