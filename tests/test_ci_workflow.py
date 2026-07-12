from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]


class CiWorkflowTests(unittest.TestCase):
    def test_ci_workflow_guard_passes(self) -> None:
        result = subprocess.run(
            [sys.executable, "scripts/validate_ci_workflow.py"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("ci workflow check passed", result.stdout)

    def test_ci_workflow_runs_dependency_free_validation(self) -> None:
        workflow = (ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8")
        self.assertIn("make validate", workflow)
        self.assertNotIn("--allow-network", workflow)
        self.assertNotIn("migration-live", workflow)
        self.assertNotIn("secrets.", workflow)


if __name__ == "__main__":
    unittest.main()
