from __future__ import annotations

import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from recallgraph_ai.cli import build_demo_workflow  # noqa: E402
from recallgraph_ai.evaluation.faithfulness import run_faithfulness_suite  # noqa: E402
from recallgraph_ai.evaluation.harness import load_eval_cases  # noqa: E402


def validate_faithfulness_report(root: Path = ROOT) -> list[str]:
    workflow = build_demo_workflow(root / "data" / "sample" / "recalls.json")
    cases = load_eval_cases(root / "data" / "sample" / "eval_cases.json")
    report = run_faithfulness_suite(workflow, cases)
    failures = []
    if report["gate_status"] != "pass":
        failures.append(f"faithfulness gate failed: {report['metrics']}")
    return failures


def main() -> None:
    workflow = build_demo_workflow(ROOT / "data" / "sample" / "recalls.json")
    cases = load_eval_cases(ROOT / "data" / "sample" / "eval_cases.json")
    report = run_faithfulness_suite(workflow, cases)
    print(json.dumps(report, indent=2))
    if report["gate_status"] != "pass":
        raise SystemExit("Faithfulness gate failed")


if __name__ == "__main__":
    main()
