"""FastAPI application entrypoint for DigiLEx."""

import time
import uuid
from collections.abc import Awaitable, Callable, Generator
from contextlib import contextmanager, suppress

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.api.admin_auth import router as admin_auth_router
from app.api.admin_read import router as admin_read_router
from app.api.admin_write import router as admin_write_router
from app.api.auth import router as auth_router
from app.api.chat import router as chat_router
from app.api.compare import router as compare_router
from app.api.content import router as content_router
from app.api.deadlines import router as deadlines_router
from app.api.documents import router as documents_router
from app.api.drafts import router as drafts_router
from app.api.files import router as files_router
from app.api.health import router as health_router
from app.api.lawyer import router as lawyer_router
from app.api.public import router as public_router
from app.core.config import get_settings
from app.core.database import get_db, get_session_factory
from app.core.errors import build_error_response, register_exception_handlers
from app.core.logging import configure_logging
from app.services.request_logs import write_request_log
from app.services.settings_store import get_maintenance_state


@contextmanager
def _open_request_db(app: FastAPI) -> Generator[Session, None, None]:
    override = app.dependency_overrides.get(get_db)
    if override is not None:
        gen = override()
        session = next(gen)
        try:
            yield session
        finally:
            with suppress(StopIteration):
                next(gen)
    else:
        session: Session = get_session_factory()()
        try:
            yield session
        finally:
            session.close()


def _is_maintenance_exempt(path: str) -> bool:
    return (
        path == "/api/v1/health"
        or path.startswith("/api/v1/admin/")
        or path == "/api/v1/admin"
    )


def create_app() -> FastAPI:
    """Build and configure the FastAPI application instance."""
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/docs",
        openapi_url="/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_tracking_and_maintenance(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        started = time.perf_counter()

        response: Response | None = None
        if not _is_maintenance_exempt(request.url.path):
            try:
                with _open_request_db(app) as db:
                    enabled, message, retry_after = get_maintenance_state(db)
            except Exception:
                enabled, message, retry_after = False, "", 300
            if enabled:
                response = build_error_response(
                    503,
                    "MAINTENANCE_MODE",
                    message,
                    headers={"Retry-After": str(retry_after)},
                )

        if response is None:
            response = await call_next(request)

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        latency_ms = (time.perf_counter() - started) * 1000

        route = request.scope.get("route")
        path_template = getattr(route, "path", None) or "__unmatched__"
        user_id = getattr(request.state, "user_id", None)
        try:
            with _open_request_db(app) as db:
                write_request_log(
                    db,
                    request_id=request_id,
                    method=request.method,
                    path_template=str(path_template),
                    status=response.status_code,
                    latency_ms=latency_ms,
                    user_id=user_id,
                )
        except Exception:
            pass

        return response

    register_exception_handlers(app)
    app.include_router(health_router, prefix="/api/v1")
    app.include_router(public_router, prefix="/api/v1")
    app.include_router(admin_auth_router, prefix="/api/v1")
    app.include_router(admin_read_router, prefix="/api/v1")
    app.include_router(admin_write_router, prefix="/api/v1")
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(lawyer_router, prefix="/api/v1")
    app.include_router(documents_router, prefix="/api/v1")
    app.include_router(compare_router, prefix="/api/v1")
    app.include_router(chat_router, prefix="/api/v1")
    app.include_router(deadlines_router, prefix="/api/v1")
    app.include_router(content_router, prefix="/api/v1")
    app.include_router(drafts_router, prefix="/api/v1")
    app.include_router(files_router, prefix="/api/v1")

    return app


app = create_app()
