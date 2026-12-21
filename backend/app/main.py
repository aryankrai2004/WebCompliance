from __future__ import annotations

import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.compliance.control_registry import sync_controls_to_db
from app.compliance.engine import ALL_CONTROLS
from app.core.config import get_settings
from app.core.exceptions import AppBaseException
from app.core.logging import configure_logging
from app.database.database import SessionLocal, init_db
from app.jobs.scheduler import start_scheduler, stop_scheduler

settings = get_settings()
logger = configure_logging(settings.resolved_logs_dir)

_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        sync_controls_to_db(db, ALL_CONTROLS)
    finally:
        db.close()
    if settings.scheduler_enabled:
        start_scheduler()
    logger.info(
        "WebCompliance Scanner backend initialized (local-first mode, worker_mode=%s).",
        settings.worker_mode,
    )
    try:
        yield
    finally:
        if settings.scheduler_enabled:
            stop_scheduler()
        logger.info("WebCompliance Scanner backend shut down.")


app = FastAPI(
    title="WebCompliance Scanner API",
    version="1.0.0",
    description="Local-first HIPAA & GDPR website compliance assessment API.",
    openapi_url=f"{settings.api_v1_prefix}/openapi.json" if settings.enable_openapi_docs else None,
    docs_url=f"{settings.api_v1_prefix}/docs" if settings.enable_openapi_docs else None,
    redoc_url=None,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
)


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    if settings.security_headers_enabled:
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if request.url.path.startswith(settings.api_v1_prefix):
            response.headers.setdefault("Cache-Control", "no-store")
    return response


@app.middleware("http")
async def api_rate_limit_middleware(request: Request, call_next):
    if settings.app_env == "test":
        return await call_next(request)
    client_ip = request.client.host if request.client else "127.0.0.1"
    now = time.monotonic()
    bucket = _rate_buckets[client_ip]
    while bucket and now - bucket[0] > 60.0:
        bucket.popleft()
    if len(bucket) >= settings.api_rate_limit_per_minute:
        return JSONResponse(
            status_code=429,
            content={"code": "RATE_LIMITED", "message": "Too many API requests.", "details": None},
        )
    bucket.append(now)
    return await call_next(request)


@app.exception_handler(AppBaseException)
async def app_exception_handler(_request: Request, exc: AppBaseException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.code, "message": exc.message, "details": exc.details},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, _exc: Exception) -> JSONResponse:
    logger.exception("Unhandled backend exception")
    return JSONResponse(
        status_code=500,
        content={
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected internal error occurred.",
            "details": None,
        },
    )


app.include_router(api_router, prefix=settings.api_v1_prefix)
