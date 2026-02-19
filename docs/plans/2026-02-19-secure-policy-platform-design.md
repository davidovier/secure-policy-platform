# Secure Policy Platform - Design Document

**Date:** 2026-02-19
**Status:** Approved

## Overview

A production-grade developer platform demo demonstrating FastAPI backend engineering, Supabase RLS multi-tenant design, secure-by-default API architecture, React/Next dashboard engineering, and CI/CD discipline. Target audience: job interview for platform engineering / DevSecOps role at a bank.

## Architecture

```
secure-policy-platform/
├── apps/
│   ├── api/                    # FastAPI (Vercel Python serverless)
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── main.py         # FastAPI app + CORS
│   │   │   ├── routes/
│   │   │   │   ├── health.py
│   │   │   │   └── policy.py
│   │   │   ├── models/
│   │   │   │   ├── evidence.py
│   │   │   │   └── policy.py
│   │   │   ├── services/
│   │   │   │   ├── policy_engine.py
│   │   │   │   └── evidence_store.py
│   │   │   ├── auth/
│   │   │   │   └── jwt.py
│   │   │   └── middleware/
│   │   │       ├── correlation.py
│   │   │       └── logging.py
│   │   ├── vercel.json
│   │   └── requirements.txt
│   │
│   └── dashboard/              # Next.js App Router
│       ├── src/app/
│       │   ├── layout.tsx
│       │   ├── page.tsx        # redirect to /dashboard
│       │   └── dashboard/
│       │       ├── page.tsx    # evidence table + filters
│       │       └── evidence/[id]/page.tsx
│       ├── src/components/
│       ├── src/lib/
│       │   └── supabase.ts
│       └── package.json
│
├── packages/
│   └── shared/                 # Shared TypeScript types
│       └── src/types.ts
│
├── tests/
│   └── e2e/                    # Playwright tests
│
├── .github/workflows/ci.yml
└── README.md
```

## Data Flow

```
[GitHub Actions / CI Tool]
         │
         ▼ POST /v1/policy/evaluate
┌─────────────────────────────────────┐
│          FastAPI (Vercel)           │
│  ┌─────────────────────────────┐    │
│  │ JWT Validation Middleware   │    │
│  └──────────────┬──────────────┘    │
│                 ▼                    │
│  ┌─────────────────────────────┐    │
│  │ Policy Engine               │    │
│  │ - Check critical_vulns > 0  │    │
│  │ - Check sast_high > 0       │    │
│  └──────────────┬──────────────┘    │
│                 ▼                    │
│  ┌─────────────────────────────┐    │
│  │ Evidence Store              │    │
│  │ - SHA256 hash payload       │    │
│  │ - Insert to Supabase        │    │
│  └──────────────┬──────────────┘    │
└─────────────────┼───────────────────┘
                  ▼
┌─────────────────────────────────────┐
│  Supabase Postgres (RLS enabled)    │
│  ┌─────────────────────────────┐    │
│  │ evidence table              │    │
│  │ - team_id scoped access     │    │
│  └─────────────────────────────┘    │
└─────────────────────────────────────┘
                  ▲
                  │ SELECT (RLS filtered)
┌─────────────────┴───────────────────┐
│     Next.js Dashboard (Vercel)      │
│  - Supabase Auth (magic link)       │
│  - Evidence table with filters      │
│  - Detail view with copy snippet    │
└─────────────────────────────────────┘
```

## API Endpoints

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/health` | GET | None | Health check |
| `/v1/policy/evaluate` | POST | JWT | Evaluate policy, store evidence |
| `/v1/evidence/{id}` | GET | JWT | Get single evidence record |
| `/v1/evidence` | GET | JWT | Query evidence with filters |

### Policy Evaluation Request

```json
{
  "team_id": "string",
  "repo": "string",
  "branch": "string",
  "stage": "string",
  "findings": {
    "critical_vulns": 0,
    "high_vulns": 0,
    "sast_high": 0
  }
}
```

### Policy Rules

1. **Deny** if `critical_vulns > 0`
2. **Deny** if `sast_high > 0`
3. **Allow** otherwise

Every evaluation stores an evidence record with SHA256 hash of payload.

## Database Schema

### Table: `evidence`

| Column | Type | Constraints |
|--------|------|-------------|
| `id` | uuid | PRIMARY KEY, DEFAULT gen_random_uuid() |
| `created_at` | timestamptz | DEFAULT now() |
| `team_id` | text | NOT NULL |
| `repo` | text | NOT NULL |
| `branch` | text | |
| `stage` | text | |
| `decision` | text | CHECK (decision IN ('allow', 'deny')) |
| `reasons` | jsonb | |
| `recommendations` | jsonb | |
| `payload_hash` | text | NOT NULL |
| `raw_payload` | jsonb | |

## Security Design

| Layer | Implementation |
|-------|----------------|
| **Authentication** | Supabase Auth (magic link) → JWT |
| **API Auth** | JWT validation dependency (all protected routes) |
| **Authorization** | RBAC: `admin`, `team`, `readonly` via JWT claims |
| **Data Isolation** | Supabase RLS policies on `team_id` |
| **Input Validation** | Pydantic models with strict types |
| **Observability** | Structured JSON logging + correlation IDs |
| **Secrets** | Vercel env vars only, no hardcoding |

## RLS Policies

```sql
-- Enable RLS
ALTER TABLE evidence ENABLE ROW LEVEL SECURITY;

-- Teams can only read their own evidence (admin bypass)
CREATE POLICY "team_select" ON evidence
  FOR SELECT USING (
    team_id = (current_setting('request.jwt.claims', true)::json->>'team_id')
    OR (current_setting('request.jwt.claims', true)::json->>'role') = 'admin'
  );

-- Teams can only insert their own evidence
CREATE POLICY "team_insert" ON evidence
  FOR INSERT WITH CHECK (
    team_id = (current_setting('request.jwt.claims', true)::json->>'team_id')
  );
```

## Dashboard Pages

### `/dashboard`
- Evidence table with columns: timestamp, repo, branch, stage, decision
- Filters: repo (text), decision (dropdown), date range
- Search functionality
- Click row to navigate to detail

### `/dashboard/evidence/[id]`
- Summary card with decision badge
- Reasons list (if denied)
- Recommendations list
- Payload hash display
- Expandable raw JSON view
- Copy "GitHub Actions integration snippet" button

## Testing Strategy

### E2E Tests (Playwright)

**API Tests:**
- Health endpoint returns 200
- Policy evaluate stores evidence and returns decision
- Evidence retrieval respects auth

**UI Tests:**
- Dashboard loads authenticated
- Filters work correctly
- Detail page displays data
- Copy snippet button works

### E2E Auth Strategy
- Use Supabase Auth for production
- E2E bypass token for preview environment only (secure, scoped)

## CI Pipeline

```yaml
jobs:
  lint-and-test:
    - Install dependencies
    - Run ruff (Python linting)
    - Run mypy (type checking)
    - Run pytest
    - Build dashboard
    - Run Playwright tests
```

## Environment Variables

| Variable | Used By | Description |
|----------|---------|-------------|
| `SUPABASE_URL` | API, Dashboard | Supabase project URL |
| `SUPABASE_ANON_KEY` | Dashboard | Public anon key for client |
| `SUPABASE_SERVICE_ROLE_KEY` | API | Service role for RLS bypass |
| `JWT_SECRET` | API | JWT validation secret |

## Key Decisions

1. **Monorepo with pnpm workspaces** - Shared types, single CI pipeline
2. **Vercel for both apps** - Simplest deployment, good developer experience
3. **Supabase Auth magic link** - No password management complexity
4. **JWT claims for team_id** - Enables RLS without custom auth layer
5. **SHA256 payload hash** - Immutable audit trail for compliance
6. **E2E bypass token for preview** - Stable Playwright tests without auth flakiness
