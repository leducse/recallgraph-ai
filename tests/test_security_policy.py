from pathlib import Path
import unittest

from recallgraph_ai.security.policy import (
    build_security_posture_report,
    scan_text_for_secret_like_values,
)
from scripts.validate_security_posture import validate_security_posture


ROOT = Path(__file__).resolve().parents[1]


class SecurityPolicyTests(unittest.TestCase):
    def test_security_report_is_explicitly_not_production_ready(self) -> None:
        report = build_security_posture_report(ROOT)
        self.assertEqual(report["schema_version"], "recallgraph.security.v1")
        self.assertFalse(report["production_ready"])
        control_status = {control["name"]: control["status"] for control in report["controls"]}
        self.assertEqual(control_status["credential_free_default"], "pass")
        self.assertEqual(control_status["public_data_only"], "pass")
        self.assertEqual(control_status["auth_and_rls"], "deferred")
        self.assertEqual(control_status["audit_logging"], "partial")
        self.assertEqual(report["secret_scan"]["finding_count"], 0)

    def test_secret_like_scanner_detects_high_risk_values(self) -> None:
        findings = scan_text_for_secret_like_values(
            "\n".join(
                [
                    "safe text",
                    "AWS_SECRET_ACCESS_KEY=example-secret-value",
                    "-----BEGIN PRIVATE KEY-----",
                ]
            ),
            path="example.txt",
        )
        self.assertEqual([finding.label for finding in findings], ["aws_secret_access_key_assignment", "private_key_block"])
        self.assertEqual([finding.line for finding in findings], [2, 3])

    def test_security_posture_validator_passes_current_repo(self) -> None:
        self.assertEqual(validate_security_posture(ROOT), [])


if __name__ == "__main__":
    unittest.main()
