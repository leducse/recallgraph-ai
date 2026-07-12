# Security Threat Model: RecallGraph AI

## Project Mode

Portfolio with productionization patterns.

The current project is a local public-data demo. It should demonstrate security
judgment without claiming production readiness.

## Data Classification

### Public Source Fixtures

- Classification: public.
- Examples: CPSC recall records, openFDA enforcement records, NHTSA recall
  records, and source-shaped public fixtures.
- Storage: `data/fixtures` and normalized local SQLite stores.
- Current controls: live fetches require `--allow-network`; source fetch budget
  and backoff checks run before live fetches; source limitations are represented
  in source metadata.

### Generated Local Demo Artifacts

- Classification: generated public demo.
- Examples: risk briefs, eval summaries, trace envelopes, local audit events,
  portfolio bundles, and workbench review files derived from sample public
  records.
- Storage: ignored `outputs/` and `data/local/` directories.
- Current controls: generated artifacts are excluded from git by default;
  answers remain citation-gated; official recall completeness is explicitly
  disclaimed.

## Explicitly Prohibited In The Current Demo

- API credentials.
- Private customer investigations.
- Personal health information.
- Non-public legal or safety reports.
- Real customer notes.
- Unredacted private documents.

## Current Controls

- Credential-free default runtime.
- Allowlisted local secret-like scan over source, scripts, docs, config, and
  workflow files.
- Live public fetches require explicit `--allow-network`.
- Docker migration smoke, localhost server binding, optional dependency
  installs, remote pushes, and deploys require explicit approval.
- Query request validation, top-k bounds, source-filter validation, and HTML
  escaping are implemented.
- Local rate limits protect expensive API paths.
- Source fetch budget and backoff controls protect live public source fetches.
- Request IDs and deterministic traces provide local diagnostic evidence.
- Local audit events record actor, action, resource, outcome, and request ID for
  query/eval/readiness/recovery actions without raw prompts or answers.

## Deferred Production Controls

- Auth provider.
- Role model for viewer, analyst, admin, and service account.
- Tenant or organization model if hosted for multiple customers.
- Row-level security or equivalent tenant isolation.
- Hosted audit log sink with retention and access controls.
- Dependency vulnerability scanning.
- Secret manager and secret rotation.
- Browser security headers and content security policy.
- Retention policy for source payloads and investigation notes.

## Key Threats

### Accidental Credential Exposure

Risk: provider keys, cloud credentials, or OAuth artifacts get committed or
included in generated outputs.

Current mitigation: no credentials required; allowlisted scan checks source,
scripts, docs, config, and workflow files.

Production requirement: secret manager, CI secret scanning, pre-commit or
server-side push protection, and rotation runbook.

### Private Data Mixed Into Public Demo

Risk: private customer notes or regulated records get included in local
fixtures, traces, or portfolio artifacts.

Current mitigation: data boundaries allow only public source records and
generated public demo artifacts.

Production requirement: data classification, retention policy, object-storage
bucket controls, and private-data boundary tests.

### Cross-Tenant Data Exposure

Risk: saved questions, investigations, source payloads, or eval exports become
visible across users or organizations.

Current mitigation: not applicable locally because no users, tenants, or hosted
private records exist.

Production requirement: auth, roles, tenant-aware schema, RLS or equivalent
tenant isolation, and permission tests.

### Unsafe Rendered Output

Risk: source text or model output renders as executable HTML or script.

Current mitigation: workbench rendering escapes dynamic content; query inputs
are validated by the service layer.

Production requirement: CSP, security headers, browser regression tests, and
centralized sanitization tests.

### Audit Trail Leakage

Risk: audit events accidentally store raw prompts, answers, request bodies,
tokens, authorization headers, or secrets.

Current mitigation: local audit writer sanitizes prohibited metadata keys and
the audit drill validates the redaction boundary.

Production requirement: hosted audit schema review, retention policy,
field-level access controls, and alerting for suspicious audit events.

## Validation Commands

```bash
PYTHONPATH=src python3 -m recallgraph_ai security-report --scan-root .
PYTHONPATH=src python3 scripts/validate_security_posture.py
PYTHONPATH=src python3 -m recallgraph_ai audit-drill --project-root . --report-path outputs/audit_report.json
PYTHONPATH=src python3 scripts/validate_audit_drill.py
make security-smoke
make audit-smoke
```

`make validate` includes `security-smoke` and `audit-smoke`.
