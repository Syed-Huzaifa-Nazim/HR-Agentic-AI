from __future__ import annotations

import logging
import uuid
from contextlib import asynccontextmanager

from app.api.routes import (
    admin,
    analytics,
    auth,
    candidates,
    companies,
    health,
    interviews,
    jobs,
    notifications,
    portal,
    reports,
    resumes,
    users,
)
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.logging import configure_logging, request_id_ctx
from app.core.rate_limit import limiter
from app.database.session import SessionLocal, init_db_schema
from app.services.resume_service import sweep_stale_resumes
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

logger = logging.getLogger(__name__)


def _error_response(status_code: int, code: str, message: str, details: dict | None = None) -> JSONResponse:
    rid = request_id_ctx.get("") or str(uuid.uuid4())
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details or {},
                "request_id": rid,
            }
        },
    )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    configure_logging(settings.LOG_LEVEL)
    if settings.DATABASE_URL.startswith("sqlite"):
        init_db_schema()
    with SessionLocal() as db:
        swept = sweep_stale_resumes(db)
        if swept:
            logger.info("Swept stale processing resumes on startup", extra={"extra_fields": {"count": swept}})
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="ClaimVerify AI HR Interviewer API",
        version=settings.APP_VERSION,
        lifespan=lifespan,
    )
    app.state.limiter = limiter

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Company-Id"],
    )
    app.add_middleware(SlowAPIMiddleware)

    @app.middleware("http")
    async def request_context_middleware(request: Request, call_next):
        rid = str(uuid.uuid4())
        token = request_id_ctx.set(rid)
        try:
            response = await call_next(request)
            response.headers["X-Request-Id"] = rid
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            if settings.APP_ENV == "production":
                response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
            return response
        finally:
            request_id_ctx.reset(token)

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError):
        return _error_response(exc.status_code, exc.code, exc.message, exc.details)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError):
        return _error_response(422, "VALIDATION_ERROR", "Request validation failed", {"errors": exc.errors()})

    @app.exception_handler(RateLimitExceeded)
    async def handle_rate_limit(_request: Request, _exc: RateLimitExceeded):
        return _error_response(429, "RATE_LIMITED", "Too many requests; please try again shortly")

    @app.exception_handler(Exception)
    async def handle_unexpected(_request: Request, _exc: Exception):
        logger.exception("Unhandled internal error")
        return _error_response(500, "INTERNAL_ERROR", "An unexpected error occurred")

    for r in (
        health.router,
        auth.router,
        companies.router,
        users.router,
        jobs.router,
        candidates.router,
        resumes.router,
        interviews.router,
        portal.router,
        reports.router,
        analytics.router,
        notifications.router,
        admin.router,
    ):
        app.include_router(r)

    return app


app = create_app()
