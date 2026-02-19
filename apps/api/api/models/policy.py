"""Policy evaluation models."""
from pydantic import BaseModel, Field


class Findings(BaseModel):
    """Security findings from CI/CD pipeline."""

    critical_vulns: int = Field(ge=0, description="Number of critical vulnerabilities")
    high_vulns: int = Field(ge=0, description="Number of high vulnerabilities")
    sast_high: int = Field(ge=0, description="Number of high-severity SAST findings")


class PolicyEvaluateRequest(BaseModel):
    """Request to evaluate policy."""

    team_id: str = Field(min_length=1, max_length=100)
    repo: str = Field(min_length=1, max_length=255)
    branch: str | None = Field(default=None, max_length=255)
    stage: str | None = Field(default=None, max_length=50)
    findings: Findings


class PolicyDecision(BaseModel):
    """Policy decision result."""

    decision: str = Field(pattern="^(allow|deny)$")
    reasons: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class PolicyEvaluateResponse(BaseModel):
    """Response from policy evaluation."""

    decision: str
    evidence_id: str
    reasons: list[str]
    recommendations: list[str]
