from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import re


SECURITY_SCHEMA_VERSION = "recallgraph.security.v1"


@dataclass(frozen=True)
class DataBoundary:
    name: str
    classification: str
    allowed_data: list[str]
    prohibited_data: list[str]
    storage: str
    controls: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class SecurityControl:
    name: str
    status: str
    evidence: str
    production_target: str
    risk_if_missing: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class SecretFinding:
    path: str
    line: int
    label: str

    def to_dict(self) -> dict:
        return asdict(self)


SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("private_key_block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |)?PRIVATE KEY-----")),
    ("aws_secret_access_key_assignment", re.compile(r"\bAWS_SECRET_ACCESS_KEY\s*=\s*['\"]?[^'\"\s]{8,}")),
    ("openai_api_key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}")),
)

SCANNED_SUFFIXES = {".md", ".py", ".toml", ".yml", ".yaml"}
SCANNED_FILENAMES = {"Makefile", "README.md"}
SKIPPED_PARTS = {
    ".git",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".playwright-mcp",
    "data/local",
    "outputs",
    "tests",
    "node_modules",
    "cdk.out",
}


def build_security_posture_report(scan_root: Path | None = None) -> dict:
    root = scan_root or Path.cwd()
    findings = scan_secret_like_values(root)
    controls = _controls(findings)
    return {
        "schema_version": SECURITY_SCHEMA_VERSION,
        "project": "RecallGraph AI",
        "mode": "portfolio_with_productionization_patterns",
        "production_ready": False,
        "data_boundaries": [boundary.to_dict() for boundary in _data_boundaries()],
        "controls": [control.to_dict() for control in controls],
        "secret_scan": {
            "scanned_root": str(root),
            "finding_count": len(findings),
            "findings": [finding.to_dict() for finding in findings],
            "scope": "source, scripts, docs, config, and workflow files only",
            "skipped": sorted(SKIPPED_PARTS),
        },
        "open_gaps": [
            "No hosted auth provider yet.",
            "No row-level security yet because there is no tenant data model.",
            "No dependency vulnerability scan in baseline CI because the project has no required third-party runtime dependencies.",
            "No hosted audit log sink yet.",
            "No secret rotation workflow yet because no secrets are required for the current demo.",
        ],
    }


def scan_secret_like_values(root: Path) -> list[SecretFinding]:
    findings: list[SecretFinding] = []
    for path in _iter_scannable_files(root):
        rel_path = path.relative_to(root)
        text = path.read_text(encoding="utf-8", errors="ignore")
        findings.extend(scan_text_for_secret_like_values(text, str(rel_path)))
    return findings


def scan_text_for_secret_like_values(text: str, path: str = "<memory>") -> list[SecretFinding]:
    findings: list[SecretFinding] = []
    for index, line in enumerate(text.splitlines(), start=1):
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(line):
                findings.append(SecretFinding(path=path, line=index, label=label))
    return findings


def _iter_scannable_files(root: Path):
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        rel_parts = set(rel.parts)
        rel_text = rel.as_posix()
        if any(part in rel_parts or rel_text.startswith(f"{part}/") for part in SKIPPED_PARTS):
            continue
        if path.suffix in SCANNED_SUFFIXES or path.name in SCANNED_FILENAMES:
            yield path


def _data_boundaries() -> list[DataBoundary]:
    return [
        DataBoundary(
            name="public_source_fixtures",
            classification="public",
            allowed_data=[
                "CPSC recall records",
                "openFDA enforcement records",
                "NHTSA recall records",
                "source-shaped public fixtures",
            ],
            prohibited_data=[
                "API credentials",
                "private customer investigations",
                "personal health information",
                "non-public legal or safety reports",
            ],
            storage="data/fixtures and normalized local SQLite stores",
            controls=[
                "live fetches require explicit --allow-network",
                "source budget and backoff checks run before live fetches",
                "source limitations are carried in source metadata",
            ],
        ),
        DataBoundary(
            name="local_demo_artifacts",
            classification="generated_public_demo",
            allowed_data=[
                "risk briefs derived from sample public records",
                "eval summaries",
                "trace envelopes",
                "portfolio review bundle files",
            ],
            prohibited_data=[
                "real customer notes",
                "credentials",
                "unredacted private documents",
            ],
            storage="ignored outputs/ and data/local directories",
            controls=[
                "generated artifacts are excluded from git by default",
                "claims remain citation-gated",
                "official recall completeness is explicitly disclaimed",
            ],
        ),
    ]


def _controls(findings: list[SecretFinding]) -> list[SecurityControl]:
    secret_status = "pass" if not findings else "fail"
    return [
        SecurityControl(
            name="credential_free_default",
            status=secret_status,
            evidence=f"allowlisted scan found {len(findings)} secret-like values",
            production_target="No credentials in source; use secret manager for hosted deployments.",
            risk_if_missing="A portfolio demo could accidentally expose provider keys or cloud credentials.",
        ),
        SecurityControl(
            name="public_data_only",
            status="pass",
            evidence="current data boundaries allow only public source records and generated demo artifacts",
            production_target="Classify private investigation data and enforce retention rules before customer use.",
            risk_if_missing="Private notes or regulated data could be mixed into public demo outputs.",
        ),
        SecurityControl(
            name="explicit_external_action_gates",
            status="pass",
            evidence="live public fetches, Docker migration, optional dependency installs, server binding, deploys, and remote pushes are gated",
            production_target="Use environment-specific IAM, deployment approvals, and service accounts.",
            risk_if_missing="Local portfolio validation could mutate remote systems or call live services unexpectedly.",
        ),
        SecurityControl(
            name="input_validation_and_output_escaping",
            status="pass",
            evidence="query request validation, source-filter validation, top-k bounds, and workbench HTML escaping are implemented",
            production_target="Add schema validation, centralized sanitizer tests, CSP, and browser security headers.",
            risk_if_missing="Malformed inputs or unsafe rendered strings could create reliability or XSS issues.",
        ),
        SecurityControl(
            name="auth_and_rls",
            status="deferred",
            evidence="no private users, organizations, tenants, or hosted database writes exist in the local demo",
            production_target="Add auth provider, roles, service accounts, and tenant-aware RLS before hosted customer use.",
            risk_if_missing="A hosted multi-user version could expose saved questions, investigations, or source payloads across users.",
        ),
        SecurityControl(
            name="audit_logging",
            status="partial",
            evidence="local JSONL audit trail, audit drill, request IDs, and trace exports exist; no hosted audit log sink exists",
            production_target="Persist audit events for auth, admin actions, ingestion writes, eval exports, and sensitive record access.",
            risk_if_missing="Production incidents would lack evidence for who accessed or changed safety records.",
        ),
    ]
