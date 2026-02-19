"""Tests for policy engine."""
import pytest

from api.models.policy import Findings, PolicyDecision
from api.services.policy_engine import PolicyEngine


class TestPolicyEngine:
    """Test policy evaluation rules."""

    def test_deny_when_critical_vulns(self) -> None:
        """Should deny when critical vulnerabilities exist."""
        engine = PolicyEngine()
        findings = Findings(critical_vulns=1, high_vulns=0, sast_high=0)

        result = engine.evaluate(findings)

        assert result.decision == "deny"
        assert "critical vulnerabilities" in result.reasons[0].lower()

    def test_deny_when_sast_high(self) -> None:
        """Should deny when high-severity SAST findings exist."""
        engine = PolicyEngine()
        findings = Findings(critical_vulns=0, high_vulns=0, sast_high=1)

        result = engine.evaluate(findings)

        assert result.decision == "deny"
        assert "sast" in result.reasons[0].lower()

    def test_allow_when_no_critical_issues(self) -> None:
        """Should allow when no critical issues."""
        engine = PolicyEngine()
        findings = Findings(critical_vulns=0, high_vulns=5, sast_high=0)

        result = engine.evaluate(findings)

        assert result.decision == "allow"
        assert len(result.reasons) == 0

    def test_deny_multiple_reasons(self) -> None:
        """Should list all deny reasons."""
        engine = PolicyEngine()
        findings = Findings(critical_vulns=2, high_vulns=0, sast_high=3)

        result = engine.evaluate(findings)

        assert result.decision == "deny"
        assert len(result.reasons) == 2
