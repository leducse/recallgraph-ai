# Phase 24 Goal: Local Audit-Event Trail

## Goal

Add a dependency-free audit-event trail that proves RecallGraph AI can retain
incident-review evidence for important local actions without leaking raw prompts,
answers, request bodies, credentials, or secrets.

## Why This Phase Exists

Production AI systems need more than traces. Traces explain what happened inside
the workflow. Audit events explain which actor performed which action against
which resource, whether it succeeded, and which request ID ties it back to the
runtime path.

This phase keeps the claim honest: the project now has a local audit trail, but
it still does not have hosted auth, tenant boundaries, retention policy, or a
managed audit sink.

## Scope

- `src/recallgraph_ai/ops/audit.py`
- Optional audit hooks in `src/recallgraph_ai/api/service.py`
- `audit-drill` CLI command
- `scripts/validate_audit_drill.py`
- `make audit-smoke`, included in `make validate`
- `tests/test_audit.py`
- Generated artifacts:
  - `outputs/audit_events.jsonl`
  - `outputs/audit_report.json`
  - `outputs/audit_recovery_snapshot.json`

## Out Of Scope

- Hosted log sink.
- Auth provider.
- Tenant-aware audit views.
- SIEM integration.
- Retention policies.
- Raw prompt or answer storage inside audit metadata.

## Validation

```bash
PYTHONPATH=src python3 -m unittest tests.test_audit tests.test_api_service tests.test_security_policy
PYTHONPATH=src python3 -m recallgraph_ai audit-drill --project-root . --report-path outputs/audit_report.json
PYTHONPATH=src python3 scripts/validate_audit_drill.py
make audit-smoke
make validate
```

## Current Measured Result

- audit gate status: pass
- events written: 5
- covered actions:
  - `api.health_checked`
  - `api.query_answered`
  - `api.eval_latest_read`
  - `readiness.report_generated`
  - `recovery.drill_completed`
- missing required actions: 0
- prohibited metadata keys: 0
- invalid schemas: 0
- invalid outcomes: 0

## Interview Explanation

"I separated observability traces from audit events. Traces explain model and
agent behavior. Audit events answer the incident-review questions: who did what,
to which resource, with what outcome, and under which request ID. The local
audit drill validates coverage and redaction now, while hosted audit storage and
auth-aware access controls remain explicit production work."
