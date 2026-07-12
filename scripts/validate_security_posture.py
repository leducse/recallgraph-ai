from __future__ import annotations

from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from recallgraph_ai.security.policy import build_security_posture_report  # noqa: E402


def validate_security_posture(root: Path = ROOT) -> list[str]:
    report = build_security_posture_report(root)
    errors: list[str] = []
    if report["secret_scan"]["finding_count"] != 0:
        for finding in report["secret_scan"]["findings"]:
            errors.append(f"secret-like value: {finding['path']}:{finding['line']} {finding['label']}")
    controls = {control["name"]: control for control in report["controls"]}
    for required in [
        "credential_free_default",
        "public_data_only",
        "explicit_external_action_gates",
        "input_validation_and_output_escaping",
    ]:
        control = controls.get(required)
        if not control:
            errors.append(f"missing security control: {required}")
        elif control["status"] != "pass":
            errors.append(f"security control not passing: {required}={control['status']}")
    if report["production_ready"] is not False:
        errors.append("portfolio demo must not claim production security readiness")
    return errors


def main() -> None:
    errors = validate_security_posture()
    if errors:
        for error in errors:
            print(error)
        raise SystemExit(1)
    print("security posture check passed")


if __name__ == "__main__":
    main()
