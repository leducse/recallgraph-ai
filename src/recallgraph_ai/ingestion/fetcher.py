from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable
from urllib.request import Request, urlopen

from recallgraph_ai.ingestion.sources import (
    CPSCRecallSource,
    NHTSARecallSource,
    OpenFDAEnforcementSource,
)


@dataclass(frozen=True)
class FetchPlan:
    source: str
    url: str
    output_path: Path
    requested_units: int = 1
    policy_notes: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "url": self.url,
            "output_path": str(self.output_path),
            "requested_units": self.requested_units,
            "policy_notes": list(self.policy_notes),
        }


@dataclass(frozen=True)
class SourceFetchRule:
    max_units_per_request: int
    daily_budget_units: int
    min_interval_seconds: int


@dataclass(frozen=True)
class SourceFetchDecision:
    allowed: bool
    source: str
    requested_units: int
    remaining_after: int
    retry_after_seconds: int
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "source": self.source,
            "requested_units": self.requested_units,
            "remaining_after": self.remaining_after,
            "retry_after_seconds": self.retry_after_seconds,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class SourceFetchPolicy:
    rules: dict[str, SourceFetchRule] = field(default_factory=dict)

    @classmethod
    def default(cls) -> SourceFetchPolicy:
        return cls(
            rules={
                "cpsc": SourceFetchRule(max_units_per_request=1, daily_budget_units=25, min_interval_seconds=30),
                "openfda_food": SourceFetchRule(max_units_per_request=100, daily_budget_units=500, min_interval_seconds=10),
                "openfda_device": SourceFetchRule(max_units_per_request=100, daily_budget_units=500, min_interval_seconds=10),
                "openfda_drug": SourceFetchRule(max_units_per_request=100, daily_budget_units=500, min_interval_seconds=10),
                "nhtsa": SourceFetchRule(max_units_per_request=1, daily_budget_units=25, min_interval_seconds=30),
            }
        )

    def rule_for(self, source: str) -> SourceFetchRule:
        try:
            return self.rules[source]
        except KeyError as exc:
            raise ValueError(f"no fetch policy configured for source: {source}") from exc


class SourceFetchBudget:
    def __init__(self, now: Callable[[], float] | None = None) -> None:
        self._now = now or time.time
        self._state: dict[str, tuple[int, float, float | None]] = {}

    def check(
        self,
        plan: FetchPlan,
        rule: SourceFetchRule,
        consume: bool = False,
    ) -> SourceFetchDecision:
        now = self._now()
        used, window_start, last_fetch_at = self._state.get(plan.source, (0, now, None))
        if now - window_start >= 86_400:
            used = 0
            window_start = now
            last_fetch_at = None

        if plan.requested_units > rule.max_units_per_request:
            return SourceFetchDecision(
                allowed=False,
                source=plan.source,
                requested_units=plan.requested_units,
                remaining_after=max(rule.daily_budget_units - used, 0),
                retry_after_seconds=0,
                reason="request_limit_exceeded",
            )

        if last_fetch_at is not None:
            elapsed = now - last_fetch_at
            if elapsed < rule.min_interval_seconds:
                return SourceFetchDecision(
                    allowed=False,
                    source=plan.source,
                    requested_units=plan.requested_units,
                    remaining_after=max(rule.daily_budget_units - used, 0),
                    retry_after_seconds=max(1, int(round(rule.min_interval_seconds - elapsed))),
                    reason="source_backoff_active",
                )

        remaining_after = rule.daily_budget_units - used - plan.requested_units
        if remaining_after < 0:
            return SourceFetchDecision(
                allowed=False,
                source=plan.source,
                requested_units=plan.requested_units,
                remaining_after=max(rule.daily_budget_units - used, 0),
                retry_after_seconds=86_400,
                reason="daily_budget_exceeded",
            )

        if consume:
            self._state[plan.source] = (used + plan.requested_units, window_start, now)
        return SourceFetchDecision(
            allowed=True,
            source=plan.source,
            requested_units=plan.requested_units,
            remaining_after=remaining_after,
            retry_after_seconds=0,
            reason="allowed",
        )


def build_fetch_plan(
    source: str,
    fixture_root: Path,
    output_name: str | None = None,
    product_name: str | None = None,
    recall_id: str | None = None,
    search: str | None = None,
    limit: int = 10,
    make: str | None = None,
    model: str | None = None,
    model_year: int | None = None,
) -> FetchPlan:
    policy_notes: list[str] = []
    requested_units = 1
    if source == "cpsc":
        url = CPSCRecallSource().build_url(product_name=product_name, recall_id=recall_id)
        label = output_name or product_name or recall_id or "latest"
    elif source.startswith("openfda_"):
        endpoint = source.removeprefix("openfda_")
        bounded_limit = _bounded_limit(limit)
        requested_units = bounded_limit
        if limit != bounded_limit:
            policy_notes.append(f"limit capped at {bounded_limit}")
        url = OpenFDAEnforcementSource(endpoint).build_url(search=search, limit=bounded_limit)
        label = output_name or search or f"latest-{bounded_limit}"
    elif source == "nhtsa":
        if not make or not model or model_year is None:
            raise ValueError("nhtsa requires make, model, and model_year")
        url = NHTSARecallSource().build_url(make=make, model=model, model_year=model_year)
        label = output_name or f"{model_year}-{make}-{model}"
    else:
        raise ValueError(f"unsupported source: {source}")

    output_path = fixture_root / source / f"{slugify(label)}.json"
    return FetchPlan(
        source=source,
        url=url,
        output_path=output_path,
        requested_units=requested_units,
        policy_notes=tuple(policy_notes),
    )


def fetch_json(url: str, opener: Callable | None = None, timeout: int = 20) -> Any:
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "RecallGraphAI/0.1 portfolio fixture fetcher",
        },
    )
    open_fn = opener or urlopen
    with open_fn(request, timeout=timeout) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return json.loads(response.read().decode(charset))


def write_fixture(payload: Any, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return output_path


def fetch_and_write_fixture(
    plan: FetchPlan,
    opener: Callable | None = None,
    timeout: int = 20,
    budget: SourceFetchBudget | None = None,
    policy: SourceFetchPolicy | None = None,
) -> Path:
    decision = evaluate_fetch_budget(plan, budget=budget, policy=policy, consume=True)
    if not decision.allowed:
        raise RuntimeError(f"fetch blocked by policy: {decision.reason}")
    payload = fetch_json(plan.url, opener=opener, timeout=timeout)
    return write_fixture(payload, plan.output_path)


def evaluate_fetch_budget(
    plan: FetchPlan,
    budget: SourceFetchBudget | None = None,
    policy: SourceFetchPolicy | None = None,
    consume: bool = False,
) -> SourceFetchDecision:
    policy = policy or SourceFetchPolicy.default()
    budget = budget or SourceFetchBudget()
    return budget.check(plan, policy.rule_for(plan.source), consume=consume)


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "fixture"


def _bounded_limit(limit: int) -> int:
    if limit < 1:
        raise ValueError("limit must be >= 1")
    return min(limit, 100)
