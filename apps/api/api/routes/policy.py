"""Policy evaluation and evidence routes."""
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from supabase import create_client

from api.auth.jwt import JWTClaims, get_current_user, require_role
from api.config import get_settings
from api.models.evidence import EvidenceCreate, EvidenceResponse
from api.models.policy import PolicyEvaluateRequest, PolicyEvaluateResponse
from api.services.evidence_store import EvidenceStore
from api.services.policy_engine import PolicyEngine

router = APIRouter(prefix="/v1", tags=["Policy"])


def get_evidence_store() -> EvidenceStore:
    """Dependency to get evidence store."""
    settings = get_settings()
    client = create_client(settings.supabase_url, settings.supabase_service_role_key)
    return EvidenceStore(client)


@router.post("/policy/evaluate", response_model=PolicyEvaluateResponse)
async def evaluate_policy(
    request: PolicyEvaluateRequest,
    current_user: Annotated[JWTClaims, Depends(require_role("admin", "team"))],
    store: Annotated[EvidenceStore, Depends(get_evidence_store)],
) -> PolicyEvaluateResponse:
    """
    Evaluate policy for deployment and store evidence.

    Returns decision (allow/deny) with reasons and recommendations.
    """
    # Verify team_id matches JWT claim (unless admin)
    if current_user.role != "admin" and request.team_id != current_user.team_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot evaluate policy for another team",
        )

    # Evaluate policy
    engine = PolicyEngine()
    decision = engine.evaluate(request.findings)

    # Compute payload hash
    payload_dict = request.model_dump()
    payload_hash = store.compute_payload_hash(payload_dict)

    # Store evidence
    evidence = await store.create(
        EvidenceCreate(
            team_id=request.team_id,
            repo=request.repo,
            branch=request.branch,
            stage=request.stage,
            decision=decision.decision,
            reasons=decision.reasons,
            recommendations=decision.recommendations,
            payload_hash=payload_hash,
            raw_payload=payload_dict,
        )
    )

    return PolicyEvaluateResponse(
        decision=decision.decision,
        evidence_id=str(evidence.id),
        reasons=decision.reasons,
        recommendations=decision.recommendations,
    )


@router.get("/evidence/{evidence_id}", response_model=EvidenceResponse)
async def get_evidence(
    evidence_id: UUID,
    current_user: Annotated[JWTClaims, Depends(get_current_user)],
    store: Annotated[EvidenceStore, Depends(get_evidence_store)],
) -> EvidenceResponse:
    """Get evidence record by ID."""
    evidence = await store.get_by_id(evidence_id)

    if not evidence:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence not found",
        )

    # Check team access (RLS should handle this, but defense in depth)
    if current_user.role != "admin" and evidence.team_id != current_user.team_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    return EvidenceResponse(
        id=str(evidence.id),
        created_at=evidence.created_at.isoformat(),
        team_id=evidence.team_id,
        repo=evidence.repo,
        branch=evidence.branch,
        stage=evidence.stage,
        decision=evidence.decision,
        reasons=evidence.reasons,
        recommendations=evidence.recommendations,
        payload_hash=evidence.payload_hash,
    )


@router.get("/evidence", response_model=list[EvidenceResponse])
async def query_evidence(
    current_user: Annotated[JWTClaims, Depends(get_current_user)],
    store: Annotated[EvidenceStore, Depends(get_evidence_store)],
    repo: str | None = Query(default=None),
    decision: str | None = Query(default=None, pattern="^(allow|deny)$"),
    from_date: str | None = Query(default=None, alias="from"),
    to_date: str | None = Query(default=None, alias="to"),
    limit: int = Query(default=100, ge=1, le=1000),
) -> list[EvidenceResponse]:
    """Query evidence with filters."""
    # Use team_id from JWT for non-admin users
    team_id = current_user.team_id

    evidence_list = await store.query(
        team_id=team_id,
        repo=repo,
        decision=decision,
        from_date=from_date,
        to_date=to_date,
        limit=limit,
    )

    return [
        EvidenceResponse(
            id=str(e.id),
            created_at=e.created_at.isoformat(),
            team_id=e.team_id,
            repo=e.repo,
            branch=e.branch,
            stage=e.stage,
            decision=e.decision,
            reasons=e.reasons,
            recommendations=e.recommendations,
            payload_hash=e.payload_hash,
        )
        for e in evidence_list
    ]
