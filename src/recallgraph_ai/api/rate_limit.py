from __future__ import annotations

from dataclasses import dataclass, field
import time
from typing import Callable


@dataclass(frozen=True)
class RateLimitRule:
    limit: int
    window_seconds: int


@dataclass(frozen=True)
class RateLimitDecision:
    allowed: bool
    limit: int
    remaining: int
    reset_after_seconds: int


@dataclass(frozen=True)
class RateLimitPolicy:
    endpoint_rules: dict[str, RateLimitRule] = field(default_factory=dict)

    @classmethod
    def default(cls) -> RateLimitPolicy:
        return cls(
            endpoint_rules={
                "POST /query": RateLimitRule(limit=30, window_seconds=60),
                "GET /evals/latest": RateLimitRule(limit=10, window_seconds=60),
            }
        )

    def rule_for(self, endpoint: str) -> RateLimitRule | None:
        return self.endpoint_rules.get(endpoint)


class InMemoryRateLimiter:
    """Simple fixed-window limiter for local demos and tests."""

    def __init__(self, now: Callable[[], float] | None = None) -> None:
        self._now = now or time.time
        self._windows: dict[tuple[str, str], tuple[int, float]] = {}

    def check(self, client_id: str, endpoint: str, rule: RateLimitRule) -> RateLimitDecision:
        now = self._now()
        key = (client_id, endpoint)
        count, window_start = self._windows.get(key, (0, now))
        elapsed = now - window_start
        if elapsed >= rule.window_seconds:
            count = 0
            window_start = now
            elapsed = 0
        reset_after = max(1, int(round(rule.window_seconds - elapsed)))
        if count >= rule.limit:
            return RateLimitDecision(
                allowed=False,
                limit=rule.limit,
                remaining=0,
                reset_after_seconds=reset_after,
            )
        count += 1
        self._windows[key] = (count, window_start)
        return RateLimitDecision(
            allowed=True,
            limit=rule.limit,
            remaining=max(rule.limit - count, 0),
            reset_after_seconds=reset_after,
        )
