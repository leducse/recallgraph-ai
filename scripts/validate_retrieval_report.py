from __future__ import annotations

import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from recallgraph_ai.cli import build_demo_index  # noqa: E402
from recallgraph_ai.evaluation.retrieval import (  # noqa: E402
    load_retrieval_eval_cases,
    run_retrieval_eval_suite,
)


def validate_retrieval_report(root: Path = ROOT) -> list[str]:
    index = build_demo_index(root / "data" / "sample" / "recalls.json")
    cases = load_retrieval_eval_cases(root / "data" / "sample" / "retrieval_cases.json")
    report = run_retrieval_eval_suite(index, cases)
    failures = []
    if report["gate_status"] != "pass":
        failures.append(f"retrieval gate failed: {report['metrics']}")
    return failures


def main() -> None:
    index = build_demo_index(ROOT / "data" / "sample" / "recalls.json")
    cases = load_retrieval_eval_cases(ROOT / "data" / "sample" / "retrieval_cases.json")
    report = run_retrieval_eval_suite(index, cases)
    print(json.dumps(report, indent=2))
    if report["gate_status"] != "pass":
        raise SystemExit("Retrieval gate failed")


if __name__ == "__main__":
    main()
