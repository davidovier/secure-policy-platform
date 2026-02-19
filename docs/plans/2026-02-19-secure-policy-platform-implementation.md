# Secure Policy Platform Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a production-grade policy evaluation API with multi-tenant dashboard demonstrating DevSecOps best practices.

**Architecture:** FastAPI serverless backend on Vercel with Supabase Postgres + RLS for data isolation. Next.js App Router dashboard with Supabase Auth. Playwright E2E tests with CI/CD pipeline.

**Tech Stack:** FastAPI, Pydantic, PyJWT, Supabase (Postgres + Auth + RLS), Next.js 15, TypeScript, Tailwind CSS, Playwright, GitHub Actions

---

## Phase 1: Project Scaffolding

### Task 1: Initialize Monorepo Structure

**Files:**
- Create: `pnpm-workspace.yaml`
- Create: `package.json`
- Create: `.gitignore`
- Create: `apps/api/.gitkeep`
- Create: `apps/dashboard/.gitkeep`
- Create: `packages/shared/.gitkeep`

**Step 1: Create monorepo config**

```yaml
# pnpm-workspace.yaml
packages:
  - "apps/*"
  - "packages/*"
```

**Step 2: Create root package.json**

```json
{
  "name": "secure-policy-platform",
  "private": true,
  "scripts": {
    "dev:api": "cd apps/api && uvicorn api.main:app --reload --port 8000",
    "dev:dashboard": "pnpm --filter dashboard dev",
    "build:dashboard": "pnpm --filter dashboard build",
    "lint:api": "cd apps/api && ruff check .",
    "typecheck:api": "cd apps/api && mypy .",
    "test:api": "cd apps/api && pytest",
    "test:e2e": "pnpm --filter e2e test"
  },
  "devDependencies": {
    "turbo": "^2.0.0"
  },
  "packageManager": "pnpm@9.0.0"
}
```

**Step 3: Create .gitignore**

```gitignore
# Dependencies
node_modules/
.pnpm-store/

# Python
__pycache__/
*.pyc
.venv/
venv/
.mypy_cache/
.ruff_cache/
.pytest_cache/

# Build
.next/
out/
dist/
.vercel/

# Environment
.env
.env.local
.env*.local

# IDE
.idea/
.vscode/
*.swp

# Testing
playwright-report/
test-results/

# OS
.DS_Store
Thumbs.db
```

**Step 4: Create directory structure**

Run: `mkdir -p apps/api apps/dashboard packages/shared tests/e2e`

**Step 5: Commit**

```bash
git add .
git commit -m "chore: initialize monorepo structure with pnpm workspaces"
```

---

### Task 2: Set Up FastAPI Backend Structure

**Files:**
- Create: `apps/api/requirements.txt`
- Create: `apps/api/pyproject.toml`
- Create: `apps/api/api/__init__.py`
- Create: `apps/api/api/main.py`
- Create: `apps/api/vercel.json`

**Step 1: Create requirements.txt**

```txt
fastapi>=0.115.0,<1.0.0
uvicorn[standard]>=0.30.0
pydantic>=2.0.0
pydantic-settings>=2.0.0
python-jose[cryptography]>=3.3.0
httpx>=0.27.0
supabase>=2.0.0
structlog>=24.0.0
```

**Step 2: Create pyproject.toml**

```toml
[project]
name = "secure-policy-api"
version = "0.1.0"
requires-python = ">=3.11"

[tool.ruff]
target-version = "py311"
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I", "N", "W", "UP", "B", "C4", "SIM"]

[tool.mypy]
python_version = "3.11"
strict = true
warn_return_any = true
warn_unused_ignores = true
disallow_untyped_defs = true

[[tool.mypy.overrides]]
module = ["supabase.*", "jose.*"]
ignore_missing_imports = true

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
```

**Step 3: Create api/__init__.py**

```python
"""Secure Policy API."""
```

**Step 4: Create api/main.py (minimal)**

```python
"""FastAPI application entry point."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Secure Policy API",
    version="0.1.0",
    description="Policy evaluation and evidence tracking API",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure properly in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy"}
```

**Step 5: Create vercel.json**

```json
{
  "builds": [
    {
      "src": "api/main.py",
      "use": "@vercel/python"
    }
  ],
  "routes": [
    {
      "src": "/(.*)",
      "dest": "api/main.py"
    }
  ]
}
```

**Step 6: Test locally**

Run: `cd apps/api && python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && uvicorn api.main:app --reload --port 8000`

Expected: Server starts, `curl http://localhost:8000/health` returns `{"status":"healthy"}`

**Step 7: Commit**

```bash
git add apps/api/
git commit -m "feat(api): scaffold FastAPI application with health endpoint"
```

---

### Task 3: Set Up Supabase Database Schema

**Files:**
- Create: `apps/api/supabase/migrations/001_create_evidence_table.sql`

**Step 1: Create migration file**

```sql
-- Create evidence table for policy decisions
CREATE TABLE IF NOT EXISTS evidence (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    team_id TEXT NOT NULL,
    repo TEXT NOT NULL,
    branch TEXT,
    stage TEXT,
    decision TEXT NOT NULL CHECK (decision IN ('allow', 'deny')),
    reasons JSONB NOT NULL DEFAULT '[]'::jsonb,
    recommendations JSONB NOT NULL DEFAULT '[]'::jsonb,
    payload_hash TEXT NOT NULL,
    raw_payload JSONB
);

-- Create indexes for common queries
CREATE INDEX idx_evidence_team_id ON evidence(team_id);
CREATE INDEX idx_evidence_repo ON evidence(repo);
CREATE INDEX idx_evidence_created_at ON evidence(created_at DESC);
CREATE INDEX idx_evidence_decision ON evidence(decision);

-- Enable Row Level Security
ALTER TABLE evidence ENABLE ROW LEVEL SECURITY;

-- Policy: Teams can only SELECT their own evidence (admin bypass)
CREATE POLICY "team_select_own_evidence" ON evidence
    FOR SELECT
    USING (
        team_id = (current_setting('request.jwt.claims', true)::json->>'team_id')
        OR (current_setting('request.jwt.claims', true)::json->>'role') = 'admin'
    );

-- Policy: Teams can only INSERT their own evidence
CREATE POLICY "team_insert_own_evidence" ON evidence
    FOR INSERT
    WITH CHECK (
        team_id = (current_setting('request.jwt.claims', true)::json->>'team_id')
    );

-- Policy: Service role can do anything (for API backend)
CREATE POLICY "service_role_full_access" ON evidence
    FOR ALL
    USING (auth.role() = 'service_role');
```

**Step 2: Apply migration via Supabase MCP**

Use: `mcp__plugin_supabase_supabase__apply_migration` with the SQL above

**Step 3: Verify table exists**

Use: `mcp__plugin_supabase_supabase__list_tables` to confirm

**Step 4: Commit**

```bash
git add apps/api/supabase/
git commit -m "feat(db): create evidence table with RLS policies"
```

---

## Phase 2: API Implementation

### Task 4: Create Pydantic Models

**Files:**
- Create: `apps/api/api/models/__init__.py`
- Create: `apps/api/api/models/policy.py`
- Create: `apps/api/api/models/evidence.py`

**Step 1: Create models/__init__.py**

```python
"""Pydantic models for API."""
from api.models.evidence import Evidence, EvidenceCreate, EvidenceResponse
from api.models.policy import (
    Findings,
    PolicyDecision,
    PolicyEvaluateRequest,
    PolicyEvaluateResponse,
)

__all__ = [
    "Evidence",
    "EvidenceCreate",
    "EvidenceResponse",
    "Findings",
    "PolicyDecision",
    "PolicyEvaluateRequest",
    "PolicyEvaluateResponse",
]
```

**Step 2: Create models/policy.py**

```python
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
```

**Step 3: Create models/evidence.py**

```python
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
```

**Step 4: Commit**

```bash
git add apps/api/api/models/
git commit -m "feat(api): add Pydantic models for policy and evidence"
```

---

### Task 5: Implement Policy Engine Service

**Files:**
- Create: `apps/api/api/services/__init__.py`
- Create: `apps/api/api/services/policy_engine.py`
- Create: `apps/api/tests/__init__.py`
- Create: `apps/api/tests/test_policy_engine.py`

**Step 1: Write the failing test**

```python
# apps/api/tests/test_policy_engine.py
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
```

**Step 2: Run test to verify it fails**

Run: `cd apps/api && pytest tests/test_policy_engine.py -v`

Expected: FAIL with ModuleNotFoundError

**Step 3: Create services/__init__.py**

```python
"""Business logic services."""
from api.services.policy_engine import PolicyEngine

__all__ = ["PolicyEngine"]
```

**Step 4: Implement policy_engine.py**

```python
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
```

**Step 5: Run test to verify it passes**

Run: `cd apps/api && pytest tests/test_policy_engine.py -v`

Expected: 4 passed

**Step 6: Commit**

```bash
git add apps/api/api/services/ apps/api/tests/
git commit -m "feat(api): implement policy engine with TDD"
```

---

### Task 6: Implement Evidence Store Service

**Files:**
- Create: `apps/api/api/services/evidence_store.py`
- Create: `apps/api/api/config.py`
- Create: `apps/api/tests/test_evidence_store.py`

**Step 1: Create config.py**

```python
"""Application configuration."""
from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment."""

    supabase_url: str = ""
    supabase_service_role_key: str = ""
    jwt_secret: str = ""
    environment: str = "development"

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
```

**Step 2: Write failing test**

```python
# apps/api/tests/test_evidence_store.py
"""Tests for evidence store."""
import hashlib
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from api.models.evidence import EvidenceCreate
from api.services.evidence_store import EvidenceStore


class TestEvidenceStore:
    """Test evidence storage operations."""

    def test_compute_payload_hash(self) -> None:
        """Should compute deterministic SHA256 hash of payload."""
        store = EvidenceStore(supabase_client=MagicMock())
        payload = {"team_id": "team-1", "repo": "my-repo"}

        hash1 = store.compute_payload_hash(payload)
        hash2 = store.compute_payload_hash(payload)

        assert hash1 == hash2
        assert len(hash1) == 64  # SHA256 hex length

    def test_compute_payload_hash_deterministic(self) -> None:
        """Hash should be same regardless of dict key order."""
        store = EvidenceStore(supabase_client=MagicMock())
        payload1 = {"a": 1, "b": 2}
        payload2 = {"b": 2, "a": 1}

        assert store.compute_payload_hash(payload1) == store.compute_payload_hash(payload2)
```

**Step 3: Run test to verify it fails**

Run: `cd apps/api && pytest tests/test_evidence_store.py -v`

Expected: FAIL with ModuleNotFoundError

**Step 4: Implement evidence_store.py**

```python
"""Evidence storage service."""
import hashlib
import json
from typing import Any
from uuid import UUID

from api.models.evidence import Evidence, EvidenceCreate


class EvidenceStore:
    """Stores and retrieves evidence records from Supabase."""

    def __init__(self, supabase_client: Any) -> None:
        """Initialize with Supabase client."""
        self.client = supabase_client

    def compute_payload_hash(self, payload: dict) -> str:
        """Compute SHA256 hash of payload for integrity verification."""
        # Sort keys for deterministic hashing
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode()).hexdigest()

    async def create(self, evidence: EvidenceCreate) -> Evidence:
        """Store evidence record and return created record."""
        data = {
            "team_id": evidence.team_id,
            "repo": evidence.repo,
            "branch": evidence.branch,
            "stage": evidence.stage,
            "decision": evidence.decision,
            "reasons": evidence.reasons,
            "recommendations": evidence.recommendations,
            "payload_hash": evidence.payload_hash,
            "raw_payload": evidence.raw_payload,
        }

        result = self.client.table("evidence").insert(data).execute()
        row = result.data[0]

        return Evidence(
            id=row["id"],
            created_at=row["created_at"],
            team_id=row["team_id"],
            repo=row["repo"],
            branch=row["branch"],
            stage=row["stage"],
            decision=row["decision"],
            reasons=row["reasons"],
            recommendations=row["recommendations"],
            payload_hash=row["payload_hash"],
            raw_payload=row.get("raw_payload"),
        )

    async def get_by_id(self, evidence_id: UUID) -> Evidence | None:
        """Retrieve evidence by ID."""
        result = (
            self.client.table("evidence")
            .select("*")
            .eq("id", str(evidence_id))
            .execute()
        )

        if not result.data:
            return None

        row = result.data[0]
        return Evidence(
            id=row["id"],
            created_at=row["created_at"],
            team_id=row["team_id"],
            repo=row["repo"],
            branch=row["branch"],
            stage=row["stage"],
            decision=row["decision"],
            reasons=row["reasons"],
            recommendations=row["recommendations"],
            payload_hash=row["payload_hash"],
            raw_payload=row.get("raw_payload"),
        )

    async def query(
        self,
        team_id: str,
        repo: str | None = None,
        decision: str | None = None,
        from_date: str | None = None,
        to_date: str | None = None,
        limit: int = 100,
    ) -> list[Evidence]:
        """Query evidence with filters."""
        query = self.client.table("evidence").select("*").eq("team_id", team_id)

        if repo:
            query = query.eq("repo", repo)
        if decision:
            query = query.eq("decision", decision)
        if from_date:
            query = query.gte("created_at", from_date)
        if to_date:
            query = query.lte("created_at", to_date)

        query = query.order("created_at", desc=True).limit(limit)
        result = query.execute()

        return [
            Evidence(
                id=row["id"],
                created_at=row["created_at"],
                team_id=row["team_id"],
                repo=row["repo"],
                branch=row["branch"],
                stage=row["stage"],
                decision=row["decision"],
                reasons=row["reasons"],
                recommendations=row["recommendations"],
                payload_hash=row["payload_hash"],
                raw_payload=row.get("raw_payload"),
            )
            for row in result.data
        ]
```

**Step 5: Update services/__init__.py**

```python
"""Business logic services."""
from api.services.evidence_store import EvidenceStore
from api.services.policy_engine import PolicyEngine

__all__ = ["EvidenceStore", "PolicyEngine"]
```

**Step 6: Run test to verify it passes**

Run: `cd apps/api && pytest tests/test_evidence_store.py -v`

Expected: 2 passed

**Step 7: Commit**

```bash
git add apps/api/
git commit -m "feat(api): implement evidence store service with Supabase"
```

---

### Task 7: Implement JWT Authentication

**Files:**
- Create: `apps/api/api/auth/__init__.py`
- Create: `apps/api/api/auth/jwt.py`
- Create: `apps/api/tests/test_auth.py`

**Step 1: Write failing test**

```python
# apps/api/tests/test_auth.py
"""Tests for JWT authentication."""
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest
from fastapi import HTTPException
from jose import jwt

from api.auth.jwt import JWTClaims, decode_jwt, get_current_user


class TestJWTDecode:
    """Test JWT decoding."""

    def test_decode_valid_token(self) -> None:
        """Should decode valid JWT and return claims."""
        secret = "test-secret-key-at-least-32-chars"
        payload = {
            "sub": "user-123",
            "team_id": "team-1",
            "role": "team",
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")

        with patch("api.auth.jwt.get_settings") as mock_settings:
            mock_settings.return_value.jwt_secret = secret
            claims = decode_jwt(token)

        assert claims.sub == "user-123"
        assert claims.team_id == "team-1"
        assert claims.role == "team"

    def test_decode_expired_token(self) -> None:
        """Should raise error for expired token."""
        secret = "test-secret-key-at-least-32-chars"
        payload = {
            "sub": "user-123",
            "team_id": "team-1",
            "role": "team",
            "exp": datetime.now(timezone.utc) - timedelta(hours=1),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")

        with patch("api.auth.jwt.get_settings") as mock_settings:
            mock_settings.return_value.jwt_secret = secret
            with pytest.raises(HTTPException) as exc_info:
                decode_jwt(token)

        assert exc_info.value.status_code == 401

    def test_decode_invalid_token(self) -> None:
        """Should raise error for invalid token."""
        with patch("api.auth.jwt.get_settings") as mock_settings:
            mock_settings.return_value.jwt_secret = "secret"
            with pytest.raises(HTTPException) as exc_info:
                decode_jwt("invalid-token")

        assert exc_info.value.status_code == 401
```

**Step 2: Run test to verify it fails**

Run: `cd apps/api && pytest tests/test_auth.py -v`

Expected: FAIL with ModuleNotFoundError

**Step 3: Create auth/__init__.py**

```python
"""Authentication module."""
from api.auth.jwt import JWTClaims, get_current_user

__all__ = ["JWTClaims", "get_current_user"]
```

**Step 4: Implement jwt.py**

```python
"""JWT authentication utilities."""
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel

from api.config import get_settings

security = HTTPBearer()


class JWTClaims(BaseModel):
    """JWT token claims."""

    sub: str
    team_id: str
    role: str  # admin, team, readonly


def decode_jwt(token: str) -> JWTClaims:
    """Decode and validate JWT token."""
    settings = get_settings()

    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=["HS256"],
        )
        return JWTClaims(
            sub=payload["sub"],
            team_id=payload["team_id"],
            role=payload["role"],
        )
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {e}",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
) -> JWTClaims:
    """FastAPI dependency to get current authenticated user."""
    return decode_jwt(credentials.credentials)


def require_role(*allowed_roles: str):
    """Create dependency that requires specific roles."""

    async def check_role(
        current_user: Annotated[JWTClaims, Depends(get_current_user)],
    ) -> JWTClaims:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role}' not allowed. Required: {allowed_roles}",
            )
        return current_user

    return check_role
```

**Step 5: Run test to verify it passes**

Run: `cd apps/api && pytest tests/test_auth.py -v`

Expected: 3 passed

**Step 6: Commit**

```bash
git add apps/api/api/auth/ apps/api/tests/test_auth.py
git commit -m "feat(api): implement JWT authentication with role-based access"
```

---

### Task 8: Implement Middleware (Correlation ID + Structured Logging)

**Files:**
- Create: `apps/api/api/middleware/__init__.py`
- Create: `apps/api/api/middleware/correlation.py`
- Create: `apps/api/api/middleware/logging.py`

**Step 1: Create middleware/__init__.py**

```python
"""Request middleware."""
from api.middleware.correlation import CorrelationIdMiddleware, get_correlation_id
from api.middleware.logging import configure_logging

__all__ = ["CorrelationIdMiddleware", "configure_logging", "get_correlation_id"]
```

**Step 2: Create correlation.py**

```python
"""Correlation ID middleware for request tracing."""
import uuid
from contextvars import ContextVar

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

correlation_id_var: ContextVar[str] = ContextVar("correlation_id", default="")

CORRELATION_ID_HEADER = "X-Correlation-ID"


def get_correlation_id() -> str:
    """Get current correlation ID from context."""
    return correlation_id_var.get()


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """Add correlation ID to each request for tracing."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        """Process request with correlation ID."""
        # Use provided correlation ID or generate new one
        correlation_id = request.headers.get(
            CORRELATION_ID_HEADER, str(uuid.uuid4())
        )

        # Set in context for logging
        correlation_id_var.set(correlation_id)

        # Process request
        response = await call_next(request)

        # Add to response headers
        response.headers[CORRELATION_ID_HEADER] = correlation_id

        return response
```

**Step 3: Create logging.py**

```python
"""Structured logging configuration."""
import logging
import sys

import structlog

from api.middleware.correlation import get_correlation_id


def add_correlation_id(
    logger: logging.Logger, method_name: str, event_dict: dict
) -> dict:
    """Add correlation ID to log events."""
    correlation_id = get_correlation_id()
    if correlation_id:
        event_dict["correlation_id"] = correlation_id
    return event_dict


def configure_logging(json_format: bool = True) -> None:
    """Configure structured logging with structlog."""
    processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        add_correlation_id,
    ]

    if json_format:
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer())

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )
```

**Step 4: Commit**

```bash
git add apps/api/api/middleware/
git commit -m "feat(api): add correlation ID and structured logging middleware"
```

---

### Task 9: Implement API Routes

**Files:**
- Create: `apps/api/api/routes/__init__.py`
- Create: `apps/api/api/routes/health.py`
- Create: `apps/api/api/routes/policy.py`
- Modify: `apps/api/api/main.py`

**Step 1: Create routes/__init__.py**

```python
"""API routes."""
from api.routes.health import router as health_router
from api.routes.policy import router as policy_router

__all__ = ["health_router", "policy_router"]
```

**Step 2: Create routes/health.py**

```python
"""Health check routes."""
from fastapi import APIRouter

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy"}
```

**Step 3: Create routes/policy.py**

```python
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
```

**Step 4: Update main.py**

```python
"""FastAPI application entry point."""
import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.middleware.correlation import CorrelationIdMiddleware
from api.middleware.logging import configure_logging
from api.routes import health_router, policy_router

# Configure structured logging
configure_logging(json_format=True)
logger = structlog.get_logger()

app = FastAPI(
    title="Secure Policy API",
    version="0.1.0",
    description="Policy evaluation and evidence tracking API",
)

# Add middleware
app.add_middleware(CorrelationIdMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure properly in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health_router)
app.include_router(policy_router)


@app.on_event("startup")
async def startup_event() -> None:
    """Log application startup."""
    logger.info("application_started", version="0.1.0")
```

**Step 5: Commit**

```bash
git add apps/api/api/routes/ apps/api/api/main.py
git commit -m "feat(api): implement policy evaluation and evidence routes"
```

---

## Phase 3: Dashboard Implementation

### Task 10: Initialize Next.js Dashboard

**Files:**
- Create: `apps/dashboard/package.json`
- Create: `apps/dashboard/tsconfig.json`
- Create: `apps/dashboard/next.config.js`
- Create: `apps/dashboard/tailwind.config.ts`
- Create: `apps/dashboard/postcss.config.js`
- Create: `apps/dashboard/src/app/globals.css`
- Create: `apps/dashboard/src/app/layout.tsx`
- Create: `apps/dashboard/src/app/page.tsx`

**Step 1: Create package.json**

```json
{
  "name": "dashboard",
  "version": "0.1.0",
  "private": true,
  "scripts": {
    "dev": "next dev --port 3000",
    "build": "next build",
    "start": "next start",
    "lint": "next lint"
  },
  "dependencies": {
    "@supabase/ssr": "^0.5.0",
    "@supabase/supabase-js": "^2.45.0",
    "next": "15.0.0",
    "react": "^19.0.0",
    "react-dom": "^19.0.0"
  },
  "devDependencies": {
    "@types/node": "^22.0.0",
    "@types/react": "^19.0.0",
    "@types/react-dom": "^19.0.0",
    "autoprefixer": "^10.4.20",
    "postcss": "^8.4.47",
    "tailwindcss": "^3.4.14",
    "typescript": "^5.6.0"
  }
}
```

**Step 2: Create tsconfig.json**

```json
{
  "compilerOptions": {
    "lib": ["dom", "dom.iterable", "esnext"],
    "allowJs": true,
    "skipLibCheck": true,
    "strict": true,
    "noEmit": true,
    "esModuleInterop": true,
    "module": "esnext",
    "moduleResolution": "bundler",
    "resolveJsonModule": true,
    "isolatedModules": true,
    "jsx": "preserve",
    "incremental": true,
    "plugins": [{ "name": "next" }],
    "paths": {
      "@/*": ["./src/*"]
    }
  },
  "include": ["next-env.d.ts", "**/*.ts", "**/*.tsx", ".next/types/**/*.ts"],
  "exclude": ["node_modules"]
}
```

**Step 3: Create next.config.js**

```javascript
/** @type {import('next').NextConfig} */
const nextConfig = {
  experimental: {
    typedRoutes: true,
  },
};

module.exports = nextConfig;
```

**Step 4: Create tailwind.config.ts**

```typescript
import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // Enterprise color palette
        primary: {
          50: "#f0f9ff",
          100: "#e0f2fe",
          200: "#bae6fd",
          300: "#7dd3fc",
          400: "#38bdf8",
          500: "#0ea5e9",
          600: "#0284c7",
          700: "#0369a1",
          800: "#075985",
          900: "#0c4a6e",
          950: "#082f49",
        },
      },
    },
  },
  plugins: [],
};

export default config;
```

**Step 5: Create postcss.config.js**

```javascript
module.exports = {
  plugins: {
    tailwindcss: {},
    autoprefixer: {},
  },
};
```

**Step 6: Create src/app/globals.css**

```css
@tailwind base;
@tailwind components;
@tailwind utilities;

:root {
  --background: #ffffff;
  --foreground: #171717;
}

@media (prefers-color-scheme: dark) {
  :root {
    --background: #0a0a0a;
    --foreground: #ededed;
  }
}

body {
  color: var(--foreground);
  background: var(--background);
  font-family: system-ui, -apple-system, sans-serif;
}
```

**Step 7: Create src/app/layout.tsx**

```typescript
import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Secure Policy Platform",
  description: "Policy evaluation and evidence tracking dashboard",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-gray-50 dark:bg-gray-900">
        {children}
      </body>
    </html>
  );
}
```

**Step 8: Create src/app/page.tsx**

```typescript
import { redirect } from "next/navigation";

export default function Home() {
  redirect("/dashboard");
}
```

**Step 9: Install dependencies and test**

Run: `cd apps/dashboard && pnpm install && pnpm dev`

Expected: Dashboard starts on port 3000 and redirects to /dashboard

**Step 10: Commit**

```bash
git add apps/dashboard/
git commit -m "feat(dashboard): scaffold Next.js app with Tailwind CSS"
```

---

### Task 11: Set Up Supabase Client for Dashboard

**Files:**
- Create: `apps/dashboard/src/lib/supabase/client.ts`
- Create: `apps/dashboard/src/lib/supabase/server.ts`
- Create: `apps/dashboard/src/lib/supabase/middleware.ts`
- Create: `apps/dashboard/src/middleware.ts`

**Step 1: Create client.ts**

```typescript
import { createBrowserClient } from "@supabase/ssr";

export function createClient() {
  return createBrowserClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!
  );
}
```

**Step 2: Create server.ts**

```typescript
import { createServerClient } from "@supabase/ssr";
import { cookies } from "next/headers";

export async function createClient() {
  const cookieStore = await cookies();

  return createServerClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
    {
      cookies: {
        getAll() {
          return cookieStore.getAll();
        },
        setAll(cookiesToSet) {
          try {
            cookiesToSet.forEach(({ name, value, options }) =>
              cookieStore.set(name, value, options)
            );
          } catch {
            // Server Component - ignore
          }
        },
      },
    }
  );
}
```

**Step 3: Create middleware.ts (supabase)**

```typescript
import { createServerClient } from "@supabase/ssr";
import { NextResponse, type NextRequest } from "next/server";

export async function updateSession(request: NextRequest) {
  let supabaseResponse = NextResponse.next({
    request,
  });

  const supabase = createServerClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
    {
      cookies: {
        getAll() {
          return request.cookies.getAll();
        },
        setAll(cookiesToSet) {
          cookiesToSet.forEach(({ name, value }) =>
            request.cookies.set(name, value)
          );
          supabaseResponse = NextResponse.next({
            request,
          });
          cookiesToSet.forEach(({ name, value, options }) =>
            supabaseResponse.cookies.set(name, value, options)
          );
        },
      },
    }
  );

  const {
    data: { user },
  } = await supabase.auth.getUser();

  // Protected routes
  if (
    !user &&
    request.nextUrl.pathname.startsWith("/dashboard") &&
    !request.nextUrl.pathname.startsWith("/login")
  ) {
    const url = request.nextUrl.clone();
    url.pathname = "/login";
    return NextResponse.redirect(url);
  }

  return supabaseResponse;
}
```

**Step 4: Create src/middleware.ts**

```typescript
import { type NextRequest } from "next/server";
import { updateSession } from "@/lib/supabase/middleware";

export async function middleware(request: NextRequest) {
  return await updateSession(request);
}

export const config = {
  matcher: [
    "/((?!_next/static|_next/image|favicon.ico|.*\\.(?:svg|png|jpg|jpeg|gif|webp)$).*)",
  ],
};
```

**Step 5: Commit**

```bash
git add apps/dashboard/src/lib/ apps/dashboard/src/middleware.ts
git commit -m "feat(dashboard): configure Supabase auth client with middleware"
```

---

### Task 12: Create Login Page

**Files:**
- Create: `apps/dashboard/src/app/login/page.tsx`
- Create: `apps/dashboard/src/app/login/actions.ts`

**Step 1: Create login/actions.ts**

```typescript
"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { createClient } from "@/lib/supabase/server";

export async function signInWithEmail(formData: FormData) {
  const supabase = await createClient();

  const email = formData.get("email") as string;

  const { error } = await supabase.auth.signInWithOtp({
    email,
    options: {
      emailRedirectTo: `${process.env.NEXT_PUBLIC_SITE_URL}/auth/callback`,
    },
  });

  if (error) {
    return { error: error.message };
  }

  return { success: true };
}

export async function signOut() {
  const supabase = await createClient();
  await supabase.auth.signOut();
  revalidatePath("/", "layout");
  redirect("/login");
}
```

**Step 2: Create login/page.tsx**

```typescript
"use client";

import { useState } from "react";
import { signInWithEmail } from "./actions";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [status, setStatus] = useState<"idle" | "loading" | "sent" | "error">(
    "idle"
  );
  const [errorMessage, setErrorMessage] = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setStatus("loading");
    setErrorMessage("");

    const formData = new FormData();
    formData.append("email", email);

    const result = await signInWithEmail(formData);

    if (result.error) {
      setStatus("error");
      setErrorMessage(result.error);
    } else {
      setStatus("sent");
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-gray-900 px-4">
      <div className="max-w-md w-full">
        <div className="bg-white dark:bg-gray-800 shadow-lg rounded-lg p-8">
          <div className="text-center mb-8">
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
              Secure Policy Platform
            </h1>
            <p className="text-gray-600 dark:text-gray-400 mt-2">
              Sign in with your email
            </p>
          </div>

          {status === "sent" ? (
            <div className="bg-green-50 dark:bg-green-900/20 text-green-800 dark:text-green-200 p-4 rounded-lg text-center">
              <p className="font-medium">Check your email</p>
              <p className="text-sm mt-1">
                We sent a magic link to {email}
              </p>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-6">
              <div>
                <label
                  htmlFor="email"
                  className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2"
                >
                  Email address
                </label>
                <input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  className="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-500 focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-colors"
                  placeholder="you@company.com"
                />
              </div>

              {status === "error" && (
                <div className="bg-red-50 dark:bg-red-900/20 text-red-800 dark:text-red-200 p-3 rounded-lg text-sm">
                  {errorMessage}
                </div>
              )}

              <button
                type="submit"
                disabled={status === "loading"}
                className="w-full bg-primary-600 hover:bg-primary-700 text-white font-medium py-3 px-4 rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {status === "loading" ? "Sending..." : "Send magic link"}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
```

**Step 3: Create auth callback**

Create: `apps/dashboard/src/app/auth/callback/route.ts`

```typescript
import { createClient } from "@/lib/supabase/server";
import { NextResponse } from "next/server";

export async function GET(request: Request) {
  const { searchParams, origin } = new URL(request.url);
  const code = searchParams.get("code");
  const next = searchParams.get("next") ?? "/dashboard";

  if (code) {
    const supabase = await createClient();
    const { error } = await supabase.auth.exchangeCodeForSession(code);
    if (!error) {
      return NextResponse.redirect(`${origin}${next}`);
    }
  }

  return NextResponse.redirect(`${origin}/login?error=auth_failed`);
}
```

**Step 4: Commit**

```bash
git add apps/dashboard/src/app/login/ apps/dashboard/src/app/auth/
git commit -m "feat(dashboard): implement magic link authentication"
```

---

### Task 13: Create Dashboard Layout and Evidence Table

**Files:**
- Create: `apps/dashboard/src/app/dashboard/layout.tsx`
- Create: `apps/dashboard/src/app/dashboard/page.tsx`
- Create: `apps/dashboard/src/components/Header.tsx`
- Create: `apps/dashboard/src/components/EvidenceTable.tsx`
- Create: `apps/dashboard/src/components/EvidenceFilters.tsx`

**Step 1: Create Header.tsx**

```typescript
"use client";

import { signOut } from "@/app/login/actions";

interface HeaderProps {
  userEmail: string;
}

export function Header({ userEmail }: HeaderProps) {
  return (
    <header className="bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center">
              <span className="text-white font-bold text-sm">SP</span>
            </div>
            <span className="font-semibold text-gray-900 dark:text-white">
              Secure Policy Platform
            </span>
          </div>

          <div className="flex items-center gap-4">
            <span className="text-sm text-gray-600 dark:text-gray-400">
              {userEmail}
            </span>
            <form action={signOut}>
              <button
                type="submit"
                className="text-sm text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white transition-colors"
              >
                Sign out
              </button>
            </form>
          </div>
        </div>
      </div>
    </header>
  );
}
```

**Step 2: Create EvidenceFilters.tsx**

```typescript
"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useCallback } from "react";

export function EvidenceFilters() {
  const router = useRouter();
  const searchParams = useSearchParams();

  const createQueryString = useCallback(
    (name: string, value: string) => {
      const params = new URLSearchParams(searchParams.toString());
      if (value) {
        params.set(name, value);
      } else {
        params.delete(name);
      }
      return params.toString();
    },
    [searchParams]
  );

  return (
    <div className="flex flex-wrap gap-4 mb-6">
      <input
        type="text"
        placeholder="Filter by repo..."
        defaultValue={searchParams.get("repo") ?? ""}
        onChange={(e) => {
          router.push(`/dashboard?${createQueryString("repo", e.target.value)}`);
        }}
        className="px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-500 focus:ring-2 focus:ring-primary-500 focus:border-transparent"
      />

      <select
        defaultValue={searchParams.get("decision") ?? ""}
        onChange={(e) => {
          router.push(
            `/dashboard?${createQueryString("decision", e.target.value)}`
          );
        }}
        className="px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
      >
        <option value="">All decisions</option>
        <option value="allow">Allow</option>
        <option value="deny">Deny</option>
      </select>

      <input
        type="date"
        defaultValue={searchParams.get("from") ?? ""}
        onChange={(e) => {
          router.push(`/dashboard?${createQueryString("from", e.target.value)}`);
        }}
        className="px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
      />

      <input
        type="date"
        defaultValue={searchParams.get("to") ?? ""}
        onChange={(e) => {
          router.push(`/dashboard?${createQueryString("to", e.target.value)}`);
        }}
        className="px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
      />
    </div>
  );
}
```

**Step 3: Create EvidenceTable.tsx**

```typescript
import Link from "next/link";

interface Evidence {
  id: string;
  created_at: string;
  repo: string;
  branch: string | null;
  stage: string | null;
  decision: string;
}

interface EvidenceTableProps {
  evidence: Evidence[];
}

export function EvidenceTable({ evidence }: EvidenceTableProps) {
  if (evidence.length === 0) {
    return (
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-8 text-center">
        <p className="text-gray-500 dark:text-gray-400">
          No evidence records found
        </p>
      </div>
    );
  }

  return (
    <div className="bg-white dark:bg-gray-800 rounded-lg shadow overflow-hidden">
      <table className="min-w-full divide-y divide-gray-200 dark:divide-gray-700">
        <thead className="bg-gray-50 dark:bg-gray-700">
          <tr>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
              Timestamp
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
              Repository
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
              Branch
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
              Stage
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
              Decision
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
          {evidence.map((item) => (
            <tr
              key={item.id}
              className="hover:bg-gray-50 dark:hover:bg-gray-700 cursor-pointer transition-colors"
            >
              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 dark:text-white">
                <Link href={`/dashboard/evidence/${item.id}`}>
                  {new Date(item.created_at).toLocaleString()}
                </Link>
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600 dark:text-gray-300">
                <Link href={`/dashboard/evidence/${item.id}`}>{item.repo}</Link>
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600 dark:text-gray-300">
                <Link href={`/dashboard/evidence/${item.id}`}>
                  {item.branch ?? "-"}
                </Link>
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600 dark:text-gray-300">
                <Link href={`/dashboard/evidence/${item.id}`}>
                  {item.stage ?? "-"}
                </Link>
              </td>
              <td className="px-6 py-4 whitespace-nowrap">
                <Link href={`/dashboard/evidence/${item.id}`}>
                  <span
                    className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                      item.decision === "allow"
                        ? "bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400"
                        : "bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400"
                    }`}
                  >
                    {item.decision}
                  </span>
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
```

**Step 4: Create dashboard/layout.tsx**

```typescript
import { redirect } from "next/navigation";
import { createClient } from "@/lib/supabase/server";
import { Header } from "@/components/Header";

export default async function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const supabase = await createClient();

  const {
    data: { user },
  } = await supabase.auth.getUser();

  if (!user) {
    redirect("/login");
  }

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      <Header userEmail={user.email ?? ""} />
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {children}
      </main>
    </div>
  );
}
```

**Step 5: Create dashboard/page.tsx**

```typescript
import { Suspense } from "react";
import { createClient } from "@/lib/supabase/server";
import { EvidenceFilters } from "@/components/EvidenceFilters";
import { EvidenceTable } from "@/components/EvidenceTable";

interface SearchParams {
  repo?: string;
  decision?: string;
  from?: string;
  to?: string;
}

export default async function DashboardPage({
  searchParams,
}: {
  searchParams: Promise<SearchParams>;
}) {
  const params = await searchParams;
  const supabase = await createClient();

  let query = supabase
    .from("evidence")
    .select("id, created_at, repo, branch, stage, decision")
    .order("created_at", { ascending: false })
    .limit(100);

  if (params.repo) {
    query = query.ilike("repo", `%${params.repo}%`);
  }
  if (params.decision) {
    query = query.eq("decision", params.decision);
  }
  if (params.from) {
    query = query.gte("created_at", params.from);
  }
  if (params.to) {
    query = query.lte("created_at", params.to);
  }

  const { data: evidence, error } = await query;

  if (error) {
    console.error("Error fetching evidence:", error);
  }

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-6">
        Policy Evidence
      </h1>

      <Suspense fallback={<div>Loading filters...</div>}>
        <EvidenceFilters />
      </Suspense>

      <EvidenceTable evidence={evidence ?? []} />
    </div>
  );
}
```

**Step 6: Commit**

```bash
git add apps/dashboard/src/
git commit -m "feat(dashboard): implement evidence table with filters"
```

---

### Task 14: Create Evidence Detail Page

**Files:**
- Create: `apps/dashboard/src/app/dashboard/evidence/[id]/page.tsx`
- Create: `apps/dashboard/src/components/CopySnippetButton.tsx`

**Step 1: Create CopySnippetButton.tsx**

```typescript
"use client";

import { useState } from "react";

interface CopySnippetButtonProps {
  snippet: string;
}

export function CopySnippetButton({ snippet }: CopySnippetButtonProps) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    await navigator.clipboard.writeText(snippet);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  return (
    <button
      onClick={handleCopy}
      className="inline-flex items-center gap-2 px-4 py-2 bg-primary-600 hover:bg-primary-700 text-white rounded-lg transition-colors"
    >
      {copied ? (
        <>
          <svg
            className="w-4 h-4"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M5 13l4 4L19 7"
            />
          </svg>
          Copied!
        </>
      ) : (
        <>
          <svg
            className="w-4 h-4"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"
            />
          </svg>
          Copy GitHub Actions snippet
        </>
      )}
    </button>
  );
}
```

**Step 2: Create evidence/[id]/page.tsx**

```typescript
import Link from "next/link";
import { notFound } from "next/navigation";
import { createClient } from "@/lib/supabase/server";
import { CopySnippetButton } from "@/components/CopySnippetButton";

interface EvidenceDetailPageProps {
  params: Promise<{ id: string }>;
}

export default async function EvidenceDetailPage({
  params,
}: EvidenceDetailPageProps) {
  const { id } = await params;
  const supabase = await createClient();

  const { data: evidence, error } = await supabase
    .from("evidence")
    .select("*")
    .eq("id", id)
    .single();

  if (error || !evidence) {
    notFound();
  }

  const githubSnippet = `# Add to your GitHub Actions workflow
- name: Evaluate Policy
  run: |
    curl -X POST \\
      -H "Authorization: Bearer \${{ secrets.POLICY_API_TOKEN }}" \\
      -H "Content-Type: application/json" \\
      -d '{
        "team_id": "\${{ github.repository_owner }}",
        "repo": "\${{ github.repository }}",
        "branch": "\${{ github.ref_name }}",
        "stage": "deploy",
        "findings": {
          "critical_vulns": 0,
          "high_vulns": 0,
          "sast_high": 0
        }
      }' \\
      https://your-api.vercel.app/v1/policy/evaluate`;

  return (
    <div>
      <div className="mb-6">
        <Link
          href="/dashboard"
          className="text-primary-600 hover:text-primary-700 dark:text-primary-400 text-sm"
        >
          ← Back to dashboard
        </Link>
      </div>

      <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6 mb-6">
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
            Evidence Detail
          </h1>
          <span
            className={`inline-flex px-3 py-1 text-sm font-semibold rounded-full ${
              evidence.decision === "allow"
                ? "bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400"
                : "bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400"
            }`}
          >
            {evidence.decision.toUpperCase()}
          </span>
        </div>

        <dl className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
              ID
            </dt>
            <dd className="mt-1 text-sm text-gray-900 dark:text-white font-mono">
              {evidence.id}
            </dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
              Timestamp
            </dt>
            <dd className="mt-1 text-sm text-gray-900 dark:text-white">
              {new Date(evidence.created_at).toLocaleString()}
            </dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
              Repository
            </dt>
            <dd className="mt-1 text-sm text-gray-900 dark:text-white">
              {evidence.repo}
            </dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
              Branch
            </dt>
            <dd className="mt-1 text-sm text-gray-900 dark:text-white">
              {evidence.branch ?? "-"}
            </dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
              Stage
            </dt>
            <dd className="mt-1 text-sm text-gray-900 dark:text-white">
              {evidence.stage ?? "-"}
            </dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-500 dark:text-gray-400">
              Payload Hash
            </dt>
            <dd className="mt-1 text-sm text-gray-900 dark:text-white font-mono text-xs break-all">
              {evidence.payload_hash}
            </dd>
          </div>
        </dl>
      </div>

      {evidence.reasons && evidence.reasons.length > 0 && (
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Reasons
          </h2>
          <ul className="space-y-2">
            {evidence.reasons.map((reason: string, i: number) => (
              <li
                key={i}
                className="flex items-start gap-2 text-sm text-gray-700 dark:text-gray-300"
              >
                <span className="text-red-500 mt-0.5">•</span>
                {reason}
              </li>
            ))}
          </ul>
        </div>
      )}

      {evidence.recommendations && evidence.recommendations.length > 0 && (
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Recommendations
          </h2>
          <ul className="space-y-2">
            {evidence.recommendations.map((rec: string, i: number) => (
              <li
                key={i}
                className="flex items-start gap-2 text-sm text-gray-700 dark:text-gray-300"
              >
                <span className="text-primary-500 mt-0.5">→</span>
                {rec}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6 mb-6">
        <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
          Raw Payload
        </h2>
        <details>
          <summary className="cursor-pointer text-sm text-primary-600 dark:text-primary-400 mb-2">
            Click to expand
          </summary>
          <pre className="bg-gray-100 dark:bg-gray-900 p-4 rounded-lg overflow-x-auto text-xs text-gray-800 dark:text-gray-200">
            {JSON.stringify(evidence.raw_payload, null, 2)}
          </pre>
        </details>
      </div>

      <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
        <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
          GitHub Actions Integration
        </h2>
        <CopySnippetButton snippet={githubSnippet} />
        <pre className="mt-4 bg-gray-100 dark:bg-gray-900 p-4 rounded-lg overflow-x-auto text-xs text-gray-800 dark:text-gray-200">
          {githubSnippet}
        </pre>
      </div>
    </div>
  );
}
```

**Step 3: Commit**

```bash
git add apps/dashboard/src/
git commit -m "feat(dashboard): implement evidence detail page with copy snippet"
```

---

## Phase 4: Testing & CI/CD

### Task 15: Set Up Playwright E2E Tests

**Files:**
- Create: `tests/e2e/package.json`
- Create: `tests/e2e/playwright.config.ts`
- Create: `tests/e2e/tests/api.spec.ts`
- Create: `tests/e2e/tests/dashboard.spec.ts`

**Step 1: Create package.json**

```json
{
  "name": "e2e",
  "version": "0.1.0",
  "private": true,
  "scripts": {
    "test": "playwright test",
    "test:ui": "playwright test --ui"
  },
  "devDependencies": {
    "@playwright/test": "^1.48.0"
  }
}
```

**Step 2: Create playwright.config.ts**

```typescript
import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./tests",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: "html",
  use: {
    baseURL: process.env.API_URL ?? "http://localhost:8000",
    trace: "on-first-retry",
  },
  projects: [
    {
      name: "api",
      testMatch: /api\.spec\.ts/,
    },
    {
      name: "dashboard",
      testMatch: /dashboard\.spec\.ts/,
      use: {
        ...devices["Desktop Chrome"],
        baseURL: process.env.DASHBOARD_URL ?? "http://localhost:3000",
      },
    },
  ],
});
```

**Step 3: Create tests/api.spec.ts**

```typescript
import { test, expect } from "@playwright/test";

test.describe("API", () => {
  test("health endpoint returns 200", async ({ request }) => {
    const response = await request.get("/health");
    expect(response.status()).toBe(200);
    const body = await response.json();
    expect(body.status).toBe("healthy");
  });

  test("policy evaluate requires authentication", async ({ request }) => {
    const response = await request.post("/v1/policy/evaluate", {
      data: {
        team_id: "test-team",
        repo: "test-repo",
        branch: "main",
        stage: "deploy",
        findings: {
          critical_vulns: 0,
          high_vulns: 0,
          sast_high: 0,
        },
      },
    });
    expect(response.status()).toBe(403); // No auth header
  });

  test("evidence endpoint requires authentication", async ({ request }) => {
    const response = await request.get(
      "/v1/evidence/00000000-0000-0000-0000-000000000000"
    );
    expect(response.status()).toBe(403);
  });
});
```

**Step 4: Create tests/dashboard.spec.ts**

```typescript
import { test, expect } from "@playwright/test";

test.describe("Dashboard", () => {
  test("redirects to login when unauthenticated", async ({ page }) => {
    await page.goto("/dashboard");
    await expect(page).toHaveURL(/\/login/);
  });

  test("login page renders correctly", async ({ page }) => {
    await page.goto("/login");
    await expect(
      page.getByRole("heading", { name: /Secure Policy Platform/i })
    ).toBeVisible();
    await expect(page.getByPlaceholder(/you@company.com/i)).toBeVisible();
    await expect(
      page.getByRole("button", { name: /Send magic link/i })
    ).toBeVisible();
  });

  test("login form validates email", async ({ page }) => {
    await page.goto("/login");
    const emailInput = page.getByPlaceholder(/you@company.com/i);
    const submitButton = page.getByRole("button", { name: /Send magic link/i });

    // HTML5 validation should prevent submission
    await emailInput.fill("invalid-email");
    await submitButton.click();
    await expect(page).toHaveURL(/\/login/);
  });
});
```

**Step 5: Install Playwright**

Run: `cd tests/e2e && pnpm install && pnpm exec playwright install chromium`

**Step 6: Commit**

```bash
git add tests/e2e/
git commit -m "test: add Playwright E2E tests for API and dashboard"
```

---

### Task 16: Create CI Pipeline

**Files:**
- Create: `.github/workflows/ci.yml`

**Step 1: Create ci.yml**

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

env:
  PYTHON_VERSION: "3.11"
  NODE_VERSION: "20"
  PNPM_VERSION: "9"

jobs:
  lint-api:
    name: Lint API
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: ${{ env.PYTHON_VERSION }}

      - name: Install dependencies
        run: |
          cd apps/api
          pip install ruff mypy
          pip install -r requirements.txt

      - name: Run ruff
        run: cd apps/api && ruff check .

      - name: Run mypy
        run: cd apps/api && mypy . --ignore-missing-imports

  test-api:
    name: Test API
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: ${{ env.PYTHON_VERSION }}

      - name: Install dependencies
        run: |
          cd apps/api
          pip install -r requirements.txt
          pip install pytest pytest-asyncio

      - name: Run tests
        run: cd apps/api && pytest -v

  build-dashboard:
    name: Build Dashboard
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Install pnpm
        uses: pnpm/action-setup@v4
        with:
          version: ${{ env.PNPM_VERSION }}

      - name: Set up Node
        uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: "pnpm"
          cache-dependency-path: apps/dashboard/pnpm-lock.yaml

      - name: Install dependencies
        run: cd apps/dashboard && pnpm install

      - name: Build
        run: cd apps/dashboard && pnpm build
        env:
          NEXT_PUBLIC_SUPABASE_URL: https://example.supabase.co
          NEXT_PUBLIC_SUPABASE_ANON_KEY: placeholder

  e2e:
    name: E2E Tests
    runs-on: ubuntu-latest
    needs: [lint-api, test-api, build-dashboard]
    steps:
      - uses: actions/checkout@v4

      - name: Install pnpm
        uses: pnpm/action-setup@v4
        with:
          version: ${{ env.PNPM_VERSION }}

      - name: Set up Node
        uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: "pnpm"
          cache-dependency-path: tests/e2e/pnpm-lock.yaml

      - name: Install Playwright
        run: |
          cd tests/e2e
          pnpm install
          pnpm exec playwright install chromium --with-deps

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: ${{ env.PYTHON_VERSION }}

      - name: Install API dependencies
        run: |
          cd apps/api
          pip install -r requirements.txt

      - name: Start API server
        run: |
          cd apps/api
          uvicorn api.main:app --port 8000 &
          sleep 5
        env:
          SUPABASE_URL: ""
          SUPABASE_SERVICE_ROLE_KEY: ""
          JWT_SECRET: test-secret-for-ci

      - name: Run E2E tests (API only)
        run: cd tests/e2e && pnpm test -- --project=api
        env:
          API_URL: http://localhost:8000

      - name: Upload test results
        uses: actions/upload-artifact@v4
        if: always()
        with:
          name: playwright-report
          path: tests/e2e/playwright-report/
```

**Step 2: Commit**

```bash
git add .github/
git commit -m "ci: add GitHub Actions workflow for lint, test, build, and E2E"
```

---

### Task 17: Create README

**Files:**
- Create: `README.md`

**Step 1: Write README**

```markdown
# Secure Policy Platform

A production-grade developer platform demo featuring FastAPI, Supabase RLS, and Next.js.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        GitHub Actions                           │
│                    (CI/CD + Policy Check)                        │
└───────────────────────────┬─────────────────────────────────────┘
                            │ POST /v1/policy/evaluate
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FastAPI (Vercel)                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐   │
│  │ JWT Auth     │  │ Policy       │  │ Evidence Store       │   │
│  │ Middleware   │──│ Engine       │──│ (Supabase client)    │   │
│  └──────────────┘  └──────────────┘  └──────────────────────┘   │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│               Supabase (Postgres + Auth + RLS)                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ evidence table                                           │   │
│  │ - RLS: team_id scoped access                             │   │
│  │ - Indexes: team_id, repo, created_at, decision           │   │
│  └──────────────────────────────────────────────────────────┘   │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                  Next.js Dashboard (Vercel)                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐   │
│  │ Supabase     │  │ Evidence     │  │ Evidence Detail      │   │
│  │ Auth         │──│ Table        │──│ + Copy Snippet       │   │
│  └──────────────┘  └──────────────┘  └──────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

## Security Design

### Authentication
- **Dashboard**: Supabase Auth with magic link (email OTP)
- **API**: JWT validation with RBAC (admin, team, readonly)

### Authorization (RLS)
```sql
-- Teams can only read their own evidence
CREATE POLICY "team_select" ON evidence
  FOR SELECT USING (
    team_id = (current_setting('request.jwt.claims', true)::json->>'team_id')
    OR (current_setting('request.jwt.claims', true)::json->>'role') = 'admin'
  );
```

### Policy Rules
| Condition | Decision |
|-----------|----------|
| `critical_vulns > 0` | DENY |
| `sast_high > 0` | DENY |
| Otherwise | ALLOW |

## Local Development

### Prerequisites
- Python 3.11+
- Node.js 20+
- pnpm 9+
- Supabase account

### Setup

1. **Clone and install**
```bash
git clone <repo>
cd secure-policy-platform
pnpm install
```

2. **Configure environment**
```bash
# apps/api/.env
SUPABASE_URL=your-project-url
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
JWT_SECRET=your-jwt-secret

# apps/dashboard/.env.local
NEXT_PUBLIC_SUPABASE_URL=your-project-url
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-key
NEXT_PUBLIC_SITE_URL=http://localhost:3000
```

3. **Start services**
```bash
# Terminal 1 - API
cd apps/api
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn api.main:app --reload --port 8000

# Terminal 2 - Dashboard
cd apps/dashboard
pnpm dev
```

## Example API Usage

### Evaluate Policy
```bash
curl -X POST https://your-api.vercel.app/v1/policy/evaluate \
  -H "Authorization: Bearer <jwt>" \
  -H "Content-Type: application/json" \
  -d '{
    "team_id": "my-team",
    "repo": "org/repo",
    "branch": "main",
    "stage": "deploy",
    "findings": {
      "critical_vulns": 0,
      "high_vulns": 2,
      "sast_high": 0
    }
  }'
```

### GitHub Actions Integration
```yaml
- name: Policy Check
  run: |
    RESULT=$(curl -s -X POST \
      -H "Authorization: Bearer ${{ secrets.POLICY_TOKEN }}" \
      -H "Content-Type: application/json" \
      -d '{
        "team_id": "${{ github.repository_owner }}",
        "repo": "${{ github.repository }}",
        "branch": "${{ github.ref_name }}",
        "stage": "deploy",
        "findings": {
          "critical_vulns": ${{ steps.scan.outputs.critical }},
          "high_vulns": ${{ steps.scan.outputs.high }},
          "sast_high": ${{ steps.sast.outputs.high }}
        }
      }' \
      ${{ secrets.POLICY_API_URL }}/v1/policy/evaluate)

    DECISION=$(echo $RESULT | jq -r '.decision')
    if [ "$DECISION" = "deny" ]; then
      echo "Policy denied deployment"
      echo $RESULT | jq
      exit 1
    fi
```

## Production Deployment

### Vercel Setup

1. **Import projects**
```bash
# API
cd apps/api
vercel link

# Dashboard
cd apps/dashboard
vercel link
```

2. **Configure environment variables** in Vercel dashboard

3. **Deploy**
```bash
vercel --prod
```

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | FastAPI, Pydantic, PyJWT |
| Database | Supabase Postgres + RLS |
| Auth | Supabase Auth |
| Frontend | Next.js 15, React 19, Tailwind |
| Testing | pytest, Playwright |
| CI/CD | GitHub Actions |
| Hosting | Vercel |
```

**Step 2: Commit**

```bash
git add README.md
git commit -m "docs: add comprehensive README with architecture and setup"
```

---

## Summary

**Total Tasks: 17**

| Phase | Tasks |
|-------|-------|
| 1. Scaffolding | 1-3 |
| 2. API Implementation | 4-9 |
| 3. Dashboard | 10-14 |
| 4. Testing & CI/CD | 15-17 |

**Key TDD Points:**
- Policy Engine: Test rules before implementation
- Evidence Store: Test hash computation
- JWT Auth: Test token validation and expiry
- E2E: Test auth flows and API contracts

**Security Highlights:**
- JWT validation on all protected routes
- RLS for multi-tenant data isolation
- Input validation with Pydantic
- Structured logging with correlation IDs
- No hardcoded secrets
