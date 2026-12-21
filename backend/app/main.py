from __future__ import annotations

import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.compliance.control_registry import sync_controls_to_db
from app.compliance.engine import ALL_CONTROLS
from app.core.config import Settings, get_settings
from app.core.exceptions import AppBaseException
from app.core.logging import configure_logging
from app.database.database import SessionLocal, init_db
from app.jobs.scheduler import start_scheduler, stop_scheduler

settings = get_settings()
logger = configure_logging(settings.resolved_logs_dir)

_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


def _resolve_client_ip(request: Request, app_settings: Settings) -> str:
    peer_ip = request.client.host if request.client else "127.0.0.1"
    if peer_ip in app_settings.trusted_proxy_ip_set:
        xff = request.headers.get("X-Forwarded-For", "")
        if xff:
            first_hop = xff.split(",")[0].strip()
            if first_hop:
                return first_hop[:64]
    return peer_ip


def create_app(custom_settings: Optional[Settings] = None) -> FastAPI:
    """Create and configure the FastAPI application instance with ordered CORS and security middlewares."""
    app_settings = custom_settings or get_settings()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        init_db()
        db = SessionLocal()
        try:
            sync_controls_to_db(db, ALL_CONTROLS)
        finally:
            db.close()
        if app_settings.scheduler_enabled:
            start_scheduler()
        logger.info(
            "WebCompliance Scanner backend initialized (local-first mode, worker_mode=%s).",
            app_settings.worker_mode,
        )
        try:
            yield
        finally:
            if app_settings.scheduler_enabled:
                stop_scheduler()
            logger.info("WebCompliance Scanner backend shut down.")

    fastapi_app = FastAPI(
        title="WebCompliance Scanner API",
        version="1.0.0",
        description="Local-first HIPAA & GDPR website compliance assessment API.",
        openapi_url=f"{app_settings.api_v1_prefix}/openapi.json"
        if app_settings.enable_openapi_docs
        else None,
        docs_url=f"{app_settings.api_v1_prefix}/docs" if app_settings.enable_openapi_docs else None,
        redoc_url=None,
        lifespan=lifespan,
    )

    @fastapi_app.middleware("http")
    async def api_rate_limit_middleware(request: Request, call_next):
        if app_settings.app_env == "test" or request.method == "OPTIONS":
            return await call_next(request)
        client_ip = _resolve_client_ip(request, app_settings)
        now = time.monotonic()
        bucket = _rate_buckets[client_ip]
        while bucket and now - bucket[0] > 60.0:
            bucket.popleft()
        if len(bucket) >= app_settings.api_rate_limit_per_minute:
            return JSONResponse(
                status_code=429,
                content={"code": "RATE_LIMITED", "message": "Too many API requests.", "details": None},
            )
        bucket.append(now)
        return await call_next(request)

    @fastapi_app.middleware("http")
    async def security_headers_middleware(request: Request, call_next):
        response = await call_next(request)
        if app_settings.security_headers_enabled:
            response.headers.setdefault("X-Content-Type-Options", "nosniff")
            response.headers.setdefault("X-Frame-Options", "DENY")
            response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
            response.headers.setdefault(
                "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
            )
            if request.url.path.startswith(app_settings.api_v1_prefix):
                response.headers.setdefault("Cache-Control", "no-store")
        return response

    # Register CORSMiddleware AFTER inner HTTP middlewares so CORSMiddleware wraps the app
    # (handles OPTIONS preflight before rate-limiting and emits CORS headers on error responses).
    cors_kwargs: dict[str, object] = {
        "allow_origins": app_settings.cors_origin_list,
        "allow_credentials": True,
        "allow_methods": ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        "allow_headers": [
            "Authorization",
            "Content-Type",
            "Accept",
            "Origin",
            "X-Requested-With",
            "X-CSRF-Token",
            "ngrok-skip-browser-warning",
        ],
    }
    if app_settings.cors_origin_regex:
        cors_kwargs["allow_origin_regex"] = app_settings.cors_origin_regex

    fastapi_app.add_middleware(CORSMiddleware, **cors_kwargs)  # type: ignore[arg-type]

    @fastapi_app.middleware("http")
    async def cors_diagnostics_middleware(request: Request, call_next):
        """Log safe development diagnostics when a browser OPTIONS preflight is rejected."""
        response = await call_next(request)
        if (
            request.method == "OPTIONS"
            and response.status_code == 400
            and app_settings.is_cors_diagnostics_active
            and "origin" in request.headers
        ):
            logger.warning(
                "CORS preflight rejected (status=400) | origin=%s | req_method=%s | req_headers=%s | "
                "host=%s | x_forwarded_proto=%s | allowed_origins=%s | dynamic_ngrok=%s",
                request.headers.get("origin", ""),
                request.headers.get("access-control-request-method", ""),
                request.headers.get("access-control-request-headers", ""),
                request.headers.get("host", ""),
                request.headers.get("x-forwarded-proto", ""),
                app_settings.cors_origin_list,
                app_settings.allow_dynamic_ngrok_origins,
            )
        return response

    @fastapi_app.exception_handler(AppBaseException)
    async def app_exception_handler(_request: Request, exc: AppBaseException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.code, "message": exc.message, "details": exc.details},
        )

    @fastapi_app.exception_handler(Exception)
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

    fastapi_app.include_router(api_router, prefix=app_settings.api_v1_prefix)
    return fastapi_app


app = create_app()
