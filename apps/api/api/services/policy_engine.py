"""Policy evaluation engine."""
from api.models.policy import Findings, PolicyDecision


class PolicyEngine:
    """Evaluates security findings against policy rules."""

    def evaluate(self, findings: Findings) -> PolicyDecision:
        """
        Evaluate findings and return policy decision.

        Rules:
        - Deny if critical_vulns > 0
        - Deny if sast_high > 0
        - Allow otherwise
        """
        reasons: list[str] = []
        recommendations: list[str] = []

        if findings.critical_vulns > 0:
            reasons.append(
                f"Critical vulnerabilities detected: {findings.critical_vulns}"
            )
            recommendations.append("Fix all critical vulnerabilities before deployment")

        if findings.sast_high > 0:
            reasons.append(
                f"High-severity SAST findings detected: {findings.sast_high}"
            )
            recommendations.append("Address high-severity static analysis findings")

        if reasons:
            return PolicyDecision(
                decision="deny",
                reasons=reasons,
                recommendations=recommendations,
            )

        return PolicyDecision(
            decision="allow",
            reasons=[],
            recommendations=[],
        )
