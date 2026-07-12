import importlib.util
import unittest

from recallgraph_ai.api.fastapi_app import (
    MissingFastApiDependency,
    create_app,
    route_specs_as_dicts,
)


class FastApiAdapterTests(unittest.TestCase):
    def test_route_specs_match_existing_contract(self) -> None:
        specs = route_specs_as_dicts()
        routes = {(spec["method"], spec["path"]) for spec in specs}
        self.assertEqual(
            routes,
            {
                ("GET", "/workbench"),
                ("GET", "/health"),
                ("GET", "/sources"),
                ("POST", "/query"),
                ("GET", "/evals/latest"),
            },
        )

    def test_missing_dependency_is_explicit_when_fastapi_unavailable(self) -> None:
        if importlib.util.find_spec("fastapi"):
            self.skipTest("FastAPI is installed in this environment")
        with self.assertRaises(MissingFastApiDependency) as context:
            create_app()
        self.assertIn("python -m pip install -e '.[api]'", str(context.exception))

    def test_create_app_when_fastapi_is_available(self) -> None:
        if not importlib.util.find_spec("fastapi"):
            self.skipTest("FastAPI is not installed in this environment")
        app = create_app()
        paths = {route.path for route in app.routes}
        self.assertIn("/workbench", paths)
        self.assertIn("/health", paths)
        self.assertIn("/query", paths)


if __name__ == "__main__":
    unittest.main()
