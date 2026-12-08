"""FastAPI application entrypoint with security headers and read-only guardrails."""

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import admin, ai_assistant, auth, case_studies, clients
from app.core.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        docs_url="/api/docs" if settings.app_env != "production" else None,
        redoc_url=None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["https://app.lexvault.example"] if settings.app_env == "production" else ["http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["GET", "POST"],  # Strictly NO PUT/PATCH/DELETE on public advisor surface
        allow_headers=["Authorization", "Content-Type", "X-Device-Id"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains; preload"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none';"
        return response

    app.include_router(auth.router, prefix="/api/v1")
    app.include_router(clients.router, prefix="/api/v1")
    app.include_router(case_studies.router, prefix="/api/v1")
    app.include_router(ai_assistant.router, prefix="/api/v1")
    app.include_router(admin.router, prefix="/api/v1")

    @app.get("/healthz")
    async def healthz() -> dict:
        return {"status": "ok", "case_studies_default_enabled": settings.case_studies_default_enabled}

    return app


app = create_app()
