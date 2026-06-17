# FlagFlow — Feature Flag Management Platform

Open-source feature flag management. Ship features safely without redeploying.

## Quick start

```bash
git clone <repo>
cd flagflow
docker compose up
```

The stack will:
1. Start PostgreSQL and Redis
2. Run Alembic migrations automatically
3. Seed demo data (user + workspace + 8 flags)
4. Start the FastAPI backend
5. Start the Next.js frontend

| Service  | URL                         |
|----------|-----------------------------|
| Frontend | http://localhost:3000       |
| Backend  | http://localhost:8000       |
| API docs | http://localhost:8000/api/docs |
| Postgres | localhost:5433              |
| Redis    | localhost:6380              |

## Demo credentials

```
Email:    demo@flagflow.dev
Password: flagflow123
```

## Architecture

```
flagflow/
├── backend/                # FastAPI + Python 3.11
│   ├── app/
│   │   ├── api/v1/        # Route handlers
│   │   ├── core/          # Config, security, Redis, DB
│   │   ├── models/        # SQLAlchemy ORM models
│   │   ├── schemas/       # Pydantic request/response schemas
│   │   └── seed.py        # Demo data seeder
│   ├── alembic/           # Database migrations
│   └── start.sh           # Startup: migrate → seed → serve
│
├── frontend/               # Next.js 14 + TypeScript
│   └── src/
│       ├── app/            # App Router pages
│       ├── components/     # Reusable UI components
│       ├── hooks/          # TanStack Query hooks
│       ├── lib/            # API client
│       └── store/          # Zustand auth store
│
└── docker-compose.yml
```

## Key features

- **Authentication** — JWT + refresh tokens, auto-refresh on 401
- **Multi-tenant workspaces** — slug-based routing, RBAC (owner/admin/editor/viewer)
- **Feature flags** — boolean, string, number, JSON types
- **Environments** — dev/staging/production with independent flag configs
- **Percentage rollout** — consistent MurmurHash3 bucketing (0-10,000 space)
- **Kill switch** — immediate override bypassing all rules
- **User targeting** — attribute-based rules (equals, in, contains, starts_with, etc.)
- **Audit log** — immutable record of every state change
- **Analytics** — evaluation counts from PostgreSQL (7-day chart)
- **Notifications** — in-app notification feed
- **Redis cache** — flag states cached 60s with pub/sub invalidation

## Evaluation order

```
kill_switch → disabled → targeting rules → percentage rollout → default
```

## API endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | /api/v1/auth/register | Register |
| POST | /api/v1/auth/login | Login |
| POST | /api/v1/auth/refresh | Refresh token |
| GET  | /api/v1/users/me | Current user |
| GET  | /api/v1/workspaces | List workspaces |
| POST | /api/v1/workspaces | Create workspace |
| GET  | /api/v1/{slug}/flags | List flags |
| POST | /api/v1/{slug}/flags | Create flag |
| PATCH| /api/v1/{slug}/flags/{key}/environments/{env}/toggle | Toggle |
| PATCH| /api/v1/{slug}/flags/{key}/environments/{env}/kill-switch | Kill switch |
| PATCH| /api/v1/{slug}/flags/{key}/environments/{env}/rollout | Set rollout % |
| POST | /api/v1/evaluate | Evaluate a flag |
| POST | /api/v1/evaluate/batch | Batch evaluate |
| GET  | /api/v1/{slug}/analytics/overview | Analytics overview |
| GET  | /api/v1/{slug}/audit | Audit logs |

## Development

### Backend only
```bash
cd backend
pip install -r requirements.txt
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload
```

### Frontend only
```bash
cd frontend
npm install
npm run dev
```

## Tech stack

| Layer | Technology |
|-------|------------|
| Frontend | Next.js 14, TypeScript, TailwindCSS, TanStack Query, Zustand |
| Backend | FastAPI, Python 3.11, SQLAlchemy 2.0 (async), Alembic |
| Database | PostgreSQL 16 |
| Cache | Redis 7 |
| Auth | JWT (python-jose) + bcrypt (passlib) |
| Hashing | MurmurHash3 (mmh3) for consistent rollout bucketing |
| Infrastructure | Docker Compose |
