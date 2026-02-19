"""Evidence models."""
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class EvidenceCreate(BaseModel):
    """Internal model for creating evidence records."""

    team_id: str
    repo: str
    branch: str | None
    stage: str | None
    decision: str
    reasons: list[str]
    recommendations: list[str]
    payload_hash: str
    raw_payload: dict


class Evidence(BaseModel):
    """Evidence record from database."""

    id: UUID
    created_at: datetime
    team_id: str
    repo: str
    branch: str | None
    stage: str | None
    decision: str
    reasons: list[str]
    recommendations: list[str]
    payload_hash: str
    raw_payload: dict | None = None


class EvidenceResponse(BaseModel):
    """API response for evidence."""

    id: str
    created_at: str
    team_id: str
    repo: str
    branch: str | None
    stage: str | None
    decision: str
    reasons: list[str]
    recommendations: list[str]
    payload_hash: str
