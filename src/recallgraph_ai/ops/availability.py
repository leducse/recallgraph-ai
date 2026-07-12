from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from recallgraph_ai.ingestion.fixtures import load_source_fixture
from recallgraph_ai.ingestion.sources import SourceSpec, configured_sources


DEFAULT_STALE_AFTER_DAYS = 14


@dataclass(frozen=True)
class SourceAvailability:
    name: str
    status: str
    reason: str
    records_indexed: int
    fixture_count: int
    last_success_at: str | None
    latest_event_date: str | None
    stale_after_days: int
    limitations: list[str]

    @property
    def degraded_mode(self) -> bool:
        return self.status != "ready"

    def to_dict(self) -> dict:
        payload = asdict(self)
        payload["degraded_mode"] = self.degraded_mode
        return payload


@dataclass(frozen=True)
class AvailabilityReport:
    status: str
    generated_at: str
    source_count: int
    available_source_count: int
    ready_source_count: int
    stale_source_count: int
    missing_source_count: int
    degraded_source_count: int
    sources: list[SourceAvailability]

    @property
    def degraded_mode(self) -> bool:
        return self.status != "ok"

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "generated_at": self.generated_at,
            "source_count": self.source_count,
            "available_source_count": self.available_source_count,
            "ready_source_count": self.ready_source_count,
            "stale_source_count": self.stale_source_count,
            "missing_source_count": self.missing_source_count,
            "degraded_source_count": self.degraded_source_count,
            "degraded_mode": self.degraded_mode,
            "sources": [source.to_dict() for source in self.sources],
        }


def build_source_health_report(
    fixture_root: Path = Path("data/fixtures"),
    now: datetime | None = None,
    stale_after_days: int = DEFAULT_STALE_AFTER_DAYS,
) -> AvailabilityReport:
    checked_at = now or datetime.now(timezone.utc)
    if checked_at.tzinfo is None:
        checked_at = checked_at.replace(tzinfo=timezone.utc)
    sources = [
        inspect_source_availability(spec, fixture_root, checked_at, stale_after_days)
        for spec in configured_sources()
    ]
    ready_count = sum(source.status == "ready" for source in sources)
    stale_count = sum(source.status == "stale" for source in sources)
    missing_count = sum(source.status == "missing" for source in sources)
    degraded_count = sum(source.status == "degraded" for source in sources)
    available_count = ready_count + stale_count
    if ready_count == len(sources):
        overall_status = "ok"
    elif available_count > 0:
        overall_status = "degraded"
    else:
        overall_status = "down"
    return AvailabilityReport(
        status=overall_status,
        generated_at=_isoformat(checked_at),
        source_count=len(sources),
        available_source_count=available_count,
        ready_source_count=ready_count,
        stale_source_count=stale_count,
        missing_source_count=missing_count,
        degraded_source_count=degraded_count,
        sources=sources,
    )


def inspect_source_availability(
    spec: SourceSpec,
    fixture_root: Path,
    now: datetime,
    stale_after_days: int = DEFAULT_STALE_AFTER_DAYS,
) -> SourceAvailability:
    source_dir = fixture_root / spec.name
    fixture_paths = sorted(source_dir.glob("*.json")) if source_dir.exists() else []
    if not fixture_paths:
        return SourceAvailability(
            name=spec.name,
            status="missing",
            reason="no cached source fixtures found",
            records_indexed=0,
            fixture_count=0,
            last_success_at=None,
            latest_event_date=None,
            stale_after_days=stale_after_days,
            limitations=spec.limitations,
        )

    try:
        records = []
        for fixture_path in fixture_paths:
            records.extend(record for record, _raw in load_source_fixture(fixture_path, spec.name))
    except Exception as exc:  # noqa: BLE001 - surfaced as source health, not hidden.
        return SourceAvailability(
            name=spec.name,
            status="degraded",
            reason=f"fixture parse failed: {type(exc).__name__}",
            records_indexed=0,
            fixture_count=len(fixture_paths),
            last_success_at=_latest_mtime(fixture_paths),
            latest_event_date=None,
            stale_after_days=stale_after_days,
            limitations=spec.limitations,
        )

    last_success = _latest_mtime(fixture_paths)
    latest_event_date = max((record.event_date for record in records if record.event_date), default=None)
    if not records:
        status = "degraded"
        reason = "fixtures loaded but normalized zero records"
    elif _is_stale(last_success, now, stale_after_days):
        status = "stale"
        reason = f"latest cached fixture is older than {stale_after_days} days"
    else:
        status = "ready"
        reason = "cached source fixtures are available"
    return SourceAvailability(
        name=spec.name,
        status=status,
        reason=reason,
        records_indexed=len(records),
        fixture_count=len(fixture_paths),
        last_success_at=last_success,
        latest_event_date=latest_event_date,
        stale_after_days=stale_after_days,
        limitations=spec.limitations,
    )


def _latest_mtime(paths: list[Path]) -> str:
    latest = max(path.stat().st_mtime for path in paths)
    return _isoformat(datetime.fromtimestamp(latest, tz=timezone.utc))


def _is_stale(last_success_at: str | None, now: datetime, stale_after_days: int) -> bool:
    if not last_success_at:
        return True
    last_success = datetime.fromisoformat(last_success_at.replace("Z", "+00:00"))
    return (now - last_success).total_seconds() > stale_after_days * 24 * 60 * 60


def _isoformat(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
