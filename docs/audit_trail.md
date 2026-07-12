# Local Audit Trail

RecallGraph AI includes a dependency-free local audit trail.

It is not a production audit sink. It is a tested local pattern that proves the
event shape, redaction boundary, and validation gates before hosted auth and log
infrastructure exist.

## What It Records

The audit drill writes JSONL events for:

- API health checks
- API query responses
- latest eval reads
- release readiness report generation
- recovery drill completion

Each event includes:

- schema version
- event ID
- timestamp
- actor
- action
- resource type and resource ID
- outcome
- request ID when available
- bounded metadata

The metadata intentionally excludes raw questions, answers, request bodies,
tokens, authorization headers, and secrets. Prompt-like metadata is converted to
a SHA-256 hash if it is passed to the audit writer.

## Run It

```bash
PYTHONPATH=src python3 -m recallgraph_ai audit-drill --project-root . --report-path outputs/audit_report.json
```

or:

```bash
make audit-smoke
```

Artifacts:

- `outputs/audit_events.jsonl`
- `outputs/audit_report.json`
- `outputs/audit_recovery_snapshot.json`

## Gates

The audit report validates:

- an audit file exists and contains events
- required actions are present
- events have identity fields
- metadata does not include prohibited raw-content keys
- schema versions and outcomes are valid

## Why This Matters

Traces and audit events solve different problems:

- Trace: what happened inside the AI workflow.
- Eval: whether the answer quality met a quality bar.
- Audit event: who performed an action, against what resource, and whether it
  succeeded.

A production incident review needs all three. If an analyst says a risk brief
looked wrong, the system should be able to connect the request ID, the user, the
query endpoint, the trace, the evidence, and the eval status.

## Production Target

A hosted version should route the same event shape to a durable audit sink with:

- authenticated user and service-account actors
- tenant or organization IDs
- immutable append-only storage
- retention policy
- search/export path for incident review
- access controls around audit reads
- alerts for denied, failed, or unusually expensive actions

## Current Limitation

The local trail proves the audit shape. It does not prove hosted production
controls. Auth, RLS, tenant isolation, managed retention, and hosted audit
storage remain deferred production work.
