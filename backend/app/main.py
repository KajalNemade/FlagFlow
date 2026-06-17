"""
FlagFlow — FastAPI application entry point.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.redis import close_redis, get_redis
from app.api.v1 import auth, users, workspaces, flags, environments, evaluate, analytics, audit, notifications


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await get_redis()
    yield
    # Shutdown
    await close_redis()


app = FastAPI(
    title="FlagFlow API",
    description="Feature Flag Management Platform",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routes ────────────────────────────────────────────────────────────────────
PREFIX = "/api/v1"

app.include_router(auth.router, prefix=PREFIX)
app.include_router(users.router, prefix=PREFIX)
app.include_router(workspaces.router, prefix=PREFIX)
app.include_router(flags.router, prefix=PREFIX)
app.include_router(environments.router, prefix=PREFIX)
app.include_router(evaluate.router, prefix=PREFIX)
app.include_router(analytics.router, prefix=PREFIX)
app.include_router(audit.router, prefix=PREFIX)
app.include_router(notifications.router, prefix=PREFIX)


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "flagflow-api"}
