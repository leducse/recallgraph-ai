from __future__ import annotations

from pathlib import Path


DEFAULT_WORKFLOW_PATH = Path(".github/workflows/validate.yml")

REQUIRED_SNIPPETS = [
    "name: recallgraph-validate",
    "pull_request:",
    "workflow_dispatch:",
    "permissions:",
    "contents: read",
    "actions/checkout@v4",
    "actions/setup-python@v5",
    'python-version: "3.11"',
    "python -m pip install -e .",
    "make validate",
]

FORBIDDEN_SNIPPETS = [
    "secrets.",
    "AWS_",
    "GCP_",
    "AZURE_",
    "docker compose",
    "migration-live",
    "--allow-network",
    ".[api]",
    ".[agents]",
    "deploy",
]


def validate_ci_workflow(path: Path = DEFAULT_WORKFLOW_PATH) -> list[str]:
    if not path.exists():
        return [f"missing workflow file: {path}"]
    text = path.read_text(encoding="utf-8")
    errors = []
    for snippet in REQUIRED_SNIPPETS:
        if snippet not in text:
            errors.append(f"missing required workflow snippet: {snippet}")
    for snippet in FORBIDDEN_SNIPPETS:
        if snippet in text:
            errors.append(f"forbidden workflow snippet present: {snippet}")
    return errors


def main() -> None:
    errors = validate_ci_workflow()
    if errors:
        for error in errors:
            print(error)
        raise SystemExit(1)
    print(f"ci workflow check passed: {DEFAULT_WORKFLOW_PATH}")


if __name__ == "__main__":
    main()
