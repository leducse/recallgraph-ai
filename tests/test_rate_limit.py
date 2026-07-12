import json
from pathlib import Path
import unittest

from recallgraph_ai.api.contracts import RequestContext
from recallgraph_ai.api.rate_limit import InMemoryRateLimiter, RateLimitPolicy, RateLimitRule
from recallgraph_ai.api.service import RecallGraphApiService
from recallgraph_ai.cli import build_demo_workflow


ROOT = Path(__file__).resolve().parents[1]


class FakeClock:
    def __init__(self) -> None:
        self.value = 1_000.0

    def __call__(self) -> float:
        return self.value

    def advance(self, seconds: float) -> None:
        self.value += seconds


class RateLimitTests(unittest.TestCase):
    def test_query_rate_limit_returns_429_and_retry_headers(self) -> None:
        clock = FakeClock()
        service = RecallGraphApiService(
            build_demo_workflow(ROOT / "data" / "sample" / "recalls.json"),
            rate_limiter=InMemoryRateLimiter(now=clock),
            rate_limit_policy=RateLimitPolicy({"POST /query": RateLimitRule(limit=1, window_seconds=60)}),
        )
        body = json.dumps({"question": "Which products have fire or burn risk?", "top_k": 5})
        context = RequestContext(client_id="client-a", request_id="req-a")

        first = service.handle("POST", "/query", body, context=context)
        second = service.handle("POST", "/query", body, context=context)

        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.headers["x-request-id"], "req-a")
        self.assertEqual(second.status_code, 429)
        self.assertEqual(second.body["error"]["code"], "rate_limited")
        self.assertEqual(second.body["error"]["request_id"], "req-a")
        self.assertEqual(second.headers["retry-after"], "60")

    def test_rate_limit_is_per_client_and_resets_after_window(self) -> None:
        clock = FakeClock()
        service = RecallGraphApiService(
            build_demo_workflow(ROOT / "data" / "sample" / "recalls.json"),
            rate_limiter=InMemoryRateLimiter(now=clock),
            rate_limit_policy=RateLimitPolicy({"GET /evals/latest": RateLimitRule(limit=1, window_seconds=10)}),
        )

        first = service.handle("GET", "/evals/latest", context=RequestContext(client_id="client-a"))
        blocked = service.handle("GET", "/evals/latest", context=RequestContext(client_id="client-a"))
        other_client = service.handle("GET", "/evals/latest", context=RequestContext(client_id="client-b"))
        clock.advance(11)
        reset = service.handle("GET", "/evals/latest", context=RequestContext(client_id="client-a"))

        self.assertEqual(first.status_code, 200)
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(other_client.status_code, 200)
        self.assertEqual(reset.status_code, 200)


if __name__ == "__main__":
    unittest.main()
