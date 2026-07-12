from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any
from uuid import uuid4


AUDIT_SCHEMA_VERSION = "recallgraph.audit.v1"
DEFAULT_REQUIRED_ACTIONS = (
    "api.health_checked",
    "api.query_answered",
    "api.eval_latest_read",
    "readiness.report_generated",
    "recovery.drill_completed",
)
ALLOWED_OUTCOMES = {"success", "validation_error", "rate_limited", "not_found", "error"}
PROHIBITED_METADATA_KEYS = {
    "answer",
    "api_key",
    "authorization",
    "payload",
    "question",
    "raw_body",
    "response_json",
    "secret",
    "token",
}


@dataclass(frozen=True)
class AuditEvent:
    event_id: str
    occurred_at: str
    actor: str
    action: str
    resource_type: str
    resource_id: str
    outcome: str
    request_id: str | None = None
    source: str = "local"
    schema_version: str = AUDIT_SCHEMA_VERSION
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class AuditGate:
    name: str
    passed: bool
    evidence: str
    risk_if_failed: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class LocalAuditTrail:
    """Append-only local JSONL audit trail for portfolio validation."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def record(
        self,
        action: str,
        resource_type: str,
        resource_id: str,
        *,
        actor: str = "local_system",
        outcome: str = "success",
        request_id: str | None = None,
        source: str = "local",
        metadata: dict[str, Any] | None = None,
    ) -> AuditEvent:
        if outcome not in ALLOWED_OUTCOMES:
            raise ValueError(f"Unsupported audit outcome: {outcome}")
        event = AuditEvent(
            event_id=f"evt_{uuid4().hex}",
            occurred_at=_now(),
            actor=actor,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            outcome=outcome,
            request_id=request_id,
            source=source,
            metadata=_sanitize_metadata(metadata or {}),
        )
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(event.to_dict(), sort_keys=True) + "\n")
        return event

    def reset(self) -> None:
        if self.path.exists():
            self.path.unlink()


def load_audit_events(path: Path) -> list[AuditEvent]:
    if not path.exists():
        return []
    events: list[AuditEvent] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        payload = json.loads(line)
        events.append(
            AuditEvent(
                event_id=payload["event_id"],
                occurred_at=payload["occurred_at"],
                actor=payload["actor"],
                action=payload["action"],
                resource_type=payload["resource_type"],
                resource_id=payload["resource_id"],
                outcome=payload["outcome"],
                request_id=payload.get("request_id"),
                source=payload.get("source", "local"),
                schema_version=payload.get("schema_version", AUDIT_SCHEMA_VERSION),
                metadata=payload.get("metadata", {}),
            )
        )
    return events


def build_audit_report(
    audit_path: Path,
    required_actions: tuple[str, ...] = DEFAULT_REQUIRED_ACTIONS,
) -> dict[str, Any]:
    events = load_audit_events(audit_path)
    actions = {event.action for event in events}
    missing_actions = sorted(set(required_actions) - actions)
    invalid_schema_events = [event.event_id for event in events if event.schema_version != AUDIT_SCHEMA_VERSION]
    invalid_outcomes = [event.event_id for event in events if event.outcome not in ALLOWED_OUTCOMES]
    missing_identity = [
        event.event_id
        for event in events
        if not event.event_id
        or not event.occurred_at
        or not event.actor
        or not event.action
        or not event.resource_type
        or not event.resource_id
    ]
    prohibited_metadata = [
        {"event_id": event.event_id, "paths": sorted(_prohibited_metadata_paths(event.metadata))}
        for event in events
        if _prohibited_metadata_paths(event.metadata)
    ]

    gates = [
        AuditGate(
            name="audit_file_written",
            passed=audit_path.exists() and bool(events),
            evidence=f"{len(events)} event(s) loaded from {audit_path}",
            risk_if_failed="There is no durable event trail to inspect after local validation.",
        ),
        AuditGate(
            name="required_actions_present",
            passed=not missing_actions,
            evidence=f"missing_actions={missing_actions}",
            risk_if_failed="The trail does not prove coverage of query, eval, readiness, and recovery actions.",
        ),
        AuditGate(
            name="events_have_identity_fields",
            passed=not missing_identity,
            evidence=f"missing_identity_count={len(missing_identity)}",
            risk_if_failed="Incident review would not have stable event IDs, actors, resources, or timestamps.",
        ),
        AuditGate(
            name="metadata_redaction_boundary",
            passed=not prohibited_metadata,
            evidence=f"prohibited_metadata_count={len(prohibited_metadata)}",
            risk_if_failed="Audit events could leak raw prompts, answers, tokens, or other sensitive content.",
        ),
        AuditGate(
            name="schema_and_outcome_valid",
            passed=not invalid_schema_events and not invalid_outcomes,
            evidence=f"invalid_schema={len(invalid_schema_events)}; invalid_outcomes={len(invalid_outcomes)}",
            risk_if_failed="Downstream log pipelines would receive inconsistent or unparseable events.",
        ),
    ]
    return {
        "schema_version": AUDIT_SCHEMA_VERSION,
        "audit_path": str(audit_path),
        "gate_status": "pass" if all(gate.passed for gate in gates) else "fail",
        "summary": _summarize(events),
        "required_actions": list(required_actions),
        "missing_actions": missing_actions,
        "gates": [gate.to_dict() for gate in gates],
        "events": [event.to_dict() for event in events],
        "production_notes": [
            "This is a local append-only JSONL audit trail for portfolio validation.",
            "It intentionally avoids raw questions, answers, request bodies, tokens, and secrets.",
            "A hosted version should route the same event shape to a durable audit sink with retention and access controls.",
            "Auth, RLS, tenant boundaries, and hosted audit storage remain deferred production requirements.",
        ],
    }


def run_local_audit_drill(
    project_root: Path,
    audit_path: Path,
    *,
    report_path: Path | None = None,
) -> dict[str, Any]:
    from recallgraph_ai.agents.orchestrator import RecallGraphWorkflow
    from recallgraph_ai.api.contracts import RequestContext
    from recallgraph_ai.api.service import RecallGraphApiService
    from recallgraph_ai.ingestion.pipeline import default_eval_path, load_sample_records, records_to_chunks
    from recallgraph_ai.ops.readiness import build_release_readiness_report
    from recallgraph_ai.ops.recovery import run_local_recovery_drill
    from recallgraph_ai.retrieval.index import InMemoryHybridIndex

    trail = LocalAuditTrail(audit_path)
    trail.reset()

    sample_path = project_root / "data" / "sample" / "recalls.json"
    records = load_sample_records(sample_path)
    workflow = RecallGraphWorkflow(InMemoryHybridIndex(records_to_chunks(records)))
    service = RecallGraphApiService(
        workflow,
        audit_trail=trail,
        source_fixture_root=project_root / "data" / "fixtures",
    )
    service.handle("GET", "/health", context=RequestContext(client_id="local_analyst", request_id="audit_health_001"))
    service.handle(
        "POST",
        "/query",
        json.dumps({"question": "Which recalled products show fire or burn risk?", "top_k": 5}),
        context=RequestContext(client_id="local_analyst", request_id="audit_query_001"),
    )
    service.handle(
        "GET",
        "/evals/latest",
        context=RequestContext(client_id="local_analyst", request_id="audit_eval_001"),
    )

    readiness = build_release_readiness_report(
        project_root=project_root,
        sample_path=sample_path,
        eval_path=default_eval_path(),
        fixture_root=project_root / "data" / "fixtures",
        performance_iterations=2,
    )
    trail.record(
        "readiness.report_generated",
        "release_gate",
        "local_demo",
        actor="local_validator",
        outcome="success" if readiness["local_demo_ready"] else "error",
        source="readiness-report",
        metadata={
            "local_demo_ready": readiness["local_demo_ready"],
            "production_ready": readiness["production_ready"],
            "required_failed": readiness["summary"]["required_failed"],
            "advisory_warnings": readiness["summary"]["advisory_warnings"],
        },
    )

    recovery = run_local_recovery_drill(
        fixture_root=project_root / "data" / "fixtures",
        source_db_path=project_root / "data" / "local" / "audit_recovery_source.sqlite",
        restore_db_path=project_root / "data" / "local" / "audit_recovery_restored.sqlite",
        snapshot_path=project_root / "outputs" / "audit_recovery_snapshot.json",
    )
    trail.record(
        "recovery.drill_completed",
        "recovery_drill",
        "local_sqlite_snapshot",
        actor="local_validator",
        outcome="success" if recovery["gate_status"] == "pass" else "error",
        source="recovery-drill",
        metadata={
            "gate_status": recovery["gate_status"],
            "source_records": recovery["source_stats"]["records"],
            "restored_records": recovery["restored_stats"]["records"],
            "source_chunks": recovery["source_stats"]["chunks"],
            "restored_chunks": recovery["restored_stats"]["chunks"],
            "restored_citation_count": recovery["restored_brief"]["citation_count"],
        },
    )

    report = build_audit_report(audit_path)
    if report_path:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def _summarize(events: list[AuditEvent]) -> dict[str, Any]:
    by_action: dict[str, int] = {}
    by_outcome: dict[str, int] = {}
    by_actor: dict[str, int] = {}
    for event in events:
        by_action[event.action] = by_action.get(event.action, 0) + 1
        by_outcome[event.outcome] = by_outcome.get(event.outcome, 0) + 1
        by_actor[event.actor] = by_actor.get(event.actor, 0) + 1
    return {
        "event_count": len(events),
        "actions": dict(sorted(by_action.items())),
        "outcomes": dict(sorted(by_outcome.items())),
        "actors": dict(sorted(by_actor.items())),
    }


def _sanitize_metadata(value: Any) -> Any:
    if isinstance(value, dict):
        sanitized: dict[str, Any] = {}
        for key, nested in value.items():
            if key.lower() in PROHIBITED_METADATA_KEYS:
                sanitized[f"{key}_sha256"] = _hash_text(str(nested))
                continue
            sanitized[key] = _sanitize_metadata(nested)
        return sanitized
    if isinstance(value, list):
        return [_sanitize_metadata(item) for item in value]
    return value


def _prohibited_metadata_paths(value: Any, prefix: str = "metadata") -> set[str]:
    paths: set[str] = set()
    if isinstance(value, dict):
        for key, nested in value.items():
            path = f"{prefix}.{key}"
            if key.lower() in PROHIBITED_METADATA_KEYS:
                paths.add(path)
            paths.update(_prohibited_metadata_paths(nested, path))
    elif isinstance(value, list):
        for index, nested in enumerate(value):
            paths.update(_prohibited_metadata_paths(nested, f"{prefix}[{index}]"))
    return paths


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _hash_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()
