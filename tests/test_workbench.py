import unittest

from recallgraph_ai.api.workbench import DEFAULT_WORKBENCH_QUESTION, render_workbench_html


class WorkbenchTests(unittest.TestCase):
    def test_workbench_html_references_api_contracts(self) -> None:
        html = render_workbench_html()
        self.assertIn("RecallGraph AI Workbench", html)
        self.assertIn(DEFAULT_WORKBENCH_QUESTION, html)
        self.assertIn('requestJson("/health")', html)
        self.assertIn('requestJson("/sources")', html)
        self.assertIn('requestJson("/evals/latest")', html)
        self.assertIn('requestJson("/query"', html)
        self.assertIn('id="source-filters"', html)
        self.assertIn('id="run-query"', html)
        self.assertIn('selectTab("brief")', html)


if __name__ == "__main__":
    unittest.main()
