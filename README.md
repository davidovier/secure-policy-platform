# Secure Policy Platform

A production-grade developer platform demonstrating security-by-design principles with FastAPI, Supabase, and Next.js.

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Dashboard     │────▶│   FastAPI       │────▶│   Supabase      │
│   (Next.js)     │     │   (Vercel)      │     │   (Postgres)    │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

- **Dashboard**: Next.js 16 App Router with TypeScript, Tailwind CSS
- **API**: FastAPI with Pydantic validation, JWT authentication
- **Database**: Supabase Postgres with Row Level Security (RLS)

## Features

- **Policy Engine**: Evaluates security findings and returns allow/deny decisions
- **Evidence Store**: Immutable audit trail with SHA256 payload hashing
- **Multi-tenant RLS**: Data isolation based on JWT claims
- **Magic Link Auth**: Passwordless authentication via Supabase Auth

## Project Structure

```
├── apps/
│   ├── api/                    # FastAPI backend
│   │   ├── api/
│   │   │   ├── auth/          # JWT authentication
│   │   │   ├── middleware/    # Correlation ID, logging
│   │   │   ├── routes/        # API endpoints
│   │   │   └── services/      # Policy engine, evidence store
│   │   └── tests/             # pytest tests
│   └── dashboard/             # Next.js frontend
│       ├── src/
│       │   ├── app/           # App Router pages
│       │   ├── components/    # React components
│       │   └── lib/           # Supabase client
│       └── e2e/               # Playwright tests
└── .github/workflows/         # CI pipeline
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/v1/policy/evaluate` | Evaluate policy decision |
| GET | `/v1/evidence` | List evidence records |
| GET | `/v1/evidence/{id}` | Get evidence by ID |

### Policy Evaluation

```bash
curl -X POST https://api.example.com/v1/policy/evaluate \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "team_id": "acme",
    "repo": "acme/api",
    "branch": "main",
    "stage": "deploy",
    "findings": {
      "critical_vulns": 0,
      "high_vulns": 2,
      "sast_high": 0
    }
  }'
```

**Policy Rules:**
- `DENY` if `critical_vulns > 0`
- `DENY` if `sast_high > 0`
- `ALLOW` otherwise

## Local Development

### Prerequisites

- Node.js 20+
- Python 3.11+
- pnpm 9+

### Setup

```bash
# Install dependencies
pnpm install

# API setup
cd apps/api
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run API
uvicorn api.main:app --reload --port 8000

# Dashboard setup (new terminal)
cd apps/dashboard
pnpm dev
```

### Environment Variables

**API (`apps/api/.env`):**
```
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=sb_secret_...
JWT_SECRET=your-jwt-secret
```

**Dashboard (`apps/dashboard/.env.local`):**
```
NEXT_PUBLIC_SUPABASE_URL=https://your-project.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=eyJ...
```

## Testing

```bash
# API tests
cd apps/api
pytest tests/ -v

# E2E tests
cd apps/dashboard
pnpm test:e2e
```

## Deployment

Both apps are deployed on Vercel:

- **Dashboard**: https://dashboard-davids-projects-01f612ab.vercel.app
- **API**: https://api-davids-projects-01f612ab.vercel.app

### Deploy to Vercel

```bash
# Dashboard
cd apps/dashboard
vercel --prod

# API
cd apps/api
vercel --prod
```

## Security

- **RLS Policies**: All database access filtered by `team_id` from JWT claims
- **JWT Authentication**: Bearer tokens with role-based access control
- **Payload Hashing**: Evidence records include SHA256 hash for integrity
- **CORS**: Configured for specific origins only
- **Input Validation**: Pydantic models validate all API inputs

## License

MIT
