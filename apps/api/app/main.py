"""TrustVault FastAPI Application Entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from apps.api.app.api import (
    admin,
    agreements,
    anchor,
    auth,
    community,
    consents,
    credentials,
    institutions,
    ml_router,
    sync,
    transfers,
    users,
    vault,
    verify,
    voice,
    zk,
)
from apps.api.app.core.config import get_settings
from apps.api.app.core.database import SessionLocal, init_db
from apps.api.app.core.logging import configure_logging
from apps.api.app.core.middleware import RateLimitMiddleware, SecurityHeadersMiddleware
from apps.api.app.scripts.seed import seed_database

settings = get_settings()
logger = configure_logging()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    if settings.APP_ENV in ("development", "local"):
        db = SessionLocal()
        try:
            seed_database(db)
        except Exception as exc:
            logger.warning("Seed skipped: %s", exc)
        finally:
            db.close()
    logger.info("TrustVault API started (env=%s, chain=%s)", settings.APP_ENV, settings.ACTIVE_CHAIN)
    yield


app = FastAPI(
    title="TrustVault API",
    version="1.0.0",
    description=(
        "Offline-first, voice-friendly verifiable records, smart agreements, "
        "W3C credentials, ZK selective disclosure, and low-cost remittance API."
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware)


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    logger.error("Unhandled error: %s", str(exc))
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "internal_error", "message": "Something went wrong. Please try again."}},
    )


@app.get("/health", tags=["system"])
def health():
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "env": settings.APP_ENV,
        "active_chain": settings.ACTIVE_CHAIN,
    }


prefix = settings.API_PREFIX
for r in (
    auth.router,
    users.router,
    vault.router,
    anchor.router,
    verify.router,
    agreements.router,
    credentials.router,
    transfers.router,
    consents.router,
    institutions.router,
    admin.router,
    sync.router,
    ml_router.router,
    zk.router,
    voice.router,
    community.router,
):
    app.include_router(r, prefix=prefix)
