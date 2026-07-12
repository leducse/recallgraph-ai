# Phase 16 Goal: Security Posture And Data Boundary Readiness

## Scope

Turn security from a note in the production checklist into a tested local
posture report that makes data boundaries, current controls, and deferred
production requirements explicit.

## Must Build Now

- Dependency-free security posture report.
- Data boundary definitions for public source fixtures and generated local
  artifacts.
- Local secret-like value scanner over allowlisted project files only.
- CLI command for the security report.
- Validation script and `make security-smoke` target.
- Tests for posture status, secret-like value detection, and repo validation.
- Documentation explaining the threat model and production gaps.

## Explicitly Out Of Scope

- Reading credential-bearing files.
- Scanning local databases, generated outputs, virtualenvs, or Playwright
  artifacts.
- Adding auth, RLS, dependency scanners, hosted audit sinks, or secret managers.
- Claiming production security readiness.

## Done State

- `PYTHONPATH=src python3 -m recallgraph_ai security-report --scan-root .`
  prints a security posture report.
- `PYTHONPATH=src python3 scripts/validate_security_posture.py` passes.
- `make validate` includes `security-smoke`.
- Production-stack docs distinguish current portfolio guardrails from deferred
  hosted security requirements.
