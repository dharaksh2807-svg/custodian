"""FastAPI application factory for CUSTODIAN (Phase 01 foundation)."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from custodian.api.approvals import router as approvals_router
from custodian.api.dashboard import router as dashboard_router
from custodian.api.errors import register_exception_handlers
from custodian.api.history import router as history_router
from custodian.api.incident_import import router as import_router
from custodian.api.judge import router as judge_router
from custodian.api.portable import router as portable_router
from custodian.api.remediation import router as remediation_router
from custodian.api.routes import router as api_v1_router
from custodian.api.signals import router as signals_router
from custodian.config import Settings, get_settings
from custodian.logging_utils import configure_logging, correlation_id_var
from custodian.monitor.coordinator import coordinate
from custodian.monitor.service import poll

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build and configure the FastAPI application instance."""
    resolved = settings or get_settings()
    configure_logging(resolved.log_level)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        logger.info(
            "Starting CUSTODIAN backend version=%s env=%s provider_mode=%s config_hash=%s",
            resolved.app_version,
            resolved.app_env,
            resolved.provider_mode,
            resolved.config_hash()[:12],
        )
        stopped = asyncio.Event()

        async def monitor() -> None:
            while not stopped.is_set():
                try:
                    await asyncio.to_thread(poll, resolved)
                except Exception:
                    logger.warning("Detector poll unavailable")
                with suppress(TimeoutError):
                    await asyncio.wait_for(stopped.wait(), timeout=resolved.detect_poll_sec)

        task = None
        investigation_task = None
        if (
            resolved.app_env in {"local", "demo"}
            and resolved.logiflow_reader_dsn
            and resolved.custodian_meta_dsn
        ):
            task = asyncio.create_task(monitor())
            investigation_task = asyncio.create_task(coordinate(resolved, stopped))
        try:
            yield
        finally:
            stopped.set()
            if investigation_task:
                investigation_task.cancel()
                with suppress(asyncio.CancelledError):
                    await investigation_task
            if task:
                await task
        logger.info("Shutting down CUSTODIAN backend")

    app = FastAPI(
        title="CUSTODIAN API",
        version=resolved.app_version,
        description=(
            "Evidence-verified, read-only agentic incident investigation platform. "
            "Bounded investigation, canonical verification, immutable reports and a "
            "read-only operational dashboard."
        ),
        openapi_url="/api/v1/openapi.json" if resolved.app_env != "demo" else None,
        docs_url="/api/v1/docs" if resolved.app_env in {"local", "test"} else None,
        redoc_url=None,
        lifespan=lifespan,
    )

    app.dependency_overrides[get_settings] = lambda: resolved

    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "X-Request-ID", "Idempotency-Key"],
    )

    @app.middleware("http")
    async def correlation_id_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        req_id = request.headers.get("X-Request-ID") or str(uuid4())
        token = correlation_id_var.set(req_id)
        try:
            response = await call_next(request)
            response.headers["X-Request-ID"] = req_id
            return response
        finally:
            correlation_id_var.reset(token)

    register_exception_handlers(app)
    app.include_router(api_v1_router)
    app.include_router(signals_router)
    app.include_router(dashboard_router)
    app.include_router(import_router)
    app.include_router(judge_router)
    app.include_router(portable_router)
    app.include_router(history_router)
    app.include_router(remediation_router)
    app.include_router(approvals_router)

    # Serve compiled frontend SPA when present (single-process production/local container).
    dist_dir = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if not dist_dir.exists():
        dist_dir = Path("/app/frontend/dist")
    if dist_dir.is_dir():
        assets_dir = dist_dir / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        @app.get("/", include_in_schema=False)
        async def serve_spa_root() -> FileResponse:
            return FileResponse(str(dist_dir / "index.html"))

    return app


app = create_app()
