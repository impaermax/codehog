"""FastAPI application factory for the independent CodeHogwarts JSON API."""

from __future__ import annotations

import fcntl
import logging
import re
import tempfile
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute

from app import __version__
from app.api.deps import LANG_COOKIE
from app.api.router import api_router
from app.config import settings
from app.core.security import RateLimitMiddleware, SecurityMiddleware
from app.database import SessionLocal, create_tables, engine
from app.schemas.common import HealthOut
from app.services.admin import AdminService
from app.services.auth import COOKIE, Auth, AuthError
from app.services.awards import seed_rewards
from app.services.course import reset_template_lessons
from app.services.economy import EconomyError
from app.services.exceptions import LocalizedError, ResourceLockedError, ResourceNotFoundError
from app.services.i18n import pick_language, translate
from app.services.migrate import upgrade_schema
from app.services.seed import seed_catalog

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("codehog")


def init_database() -> None:
    """Initialise schema and reference data once across all local workers."""
    settings.validate()
    lock_path = Path(tempfile.gettempdir()) / "codehog-init.lock"
    with lock_path.open("w") as lock_file:
        fcntl.flock(lock_file, fcntl.LOCK_EX)
        try:
            create_tables()
            upgrade_schema(engine)
            with SessionLocal() as session:
                skins_added = seed_catalog(session)
                medals_added, memes_added = seed_rewards(session)
                if cleared := reset_template_lessons(session):
                    logger.info("old template lessons cleared: %s", cleared)
                admin_user = AdminService(session).create_admin(settings.admin_password)
        finally:
            fcntl.flock(lock_file, fcntl.LOCK_UN)
    logger.info("admin login: %s; password is read from ADMIN_PASSWORD", admin_user.username)
    logger.info("added: %s skins, %s medals, %s memes", skins_added, medals_added, memes_added)
    logger.info("CodeHogwarts API %s is ready", __version__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_database()
    yield


def _operation_id(route: APIRoute) -> str:
    path = route.path_format.removeprefix(settings.base_path)
    method = sorted(route.methods)[0].lower()
    return re.sub(r"[^a-z0-9]+", "_", f"{method}_{path}").strip("_")


def create_app() -> FastAPI:
    base = settings.base_path
    application = FastAPI(
        title="CodeHogwarts API",
        version=__version__,
        description=(
            "Независимый JSON API тренажёра Python. Frontend находится в другом репозитории."
        ),
        lifespan=lifespan,
        docs_url=f"{base}/hog/docs",
        redoc_url=None,
        openapi_url=f"{base}/hog/openapi.json",
        generate_unique_id_function=_operation_id,
    )
    application.add_middleware(RateLimitMiddleware)
    application.add_middleware(SecurityMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type"],
        max_age=600,
    )
    application.include_router(api_router, prefix=base)

    def localized_message(request: Request, error: LocalizedError) -> str:
        language = pick_language(request.cookies.get(LANG_COOKIE))
        return translate(language, error.key, **error.params)

    @application.exception_handler(ResourceNotFoundError)
    def not_found(request: Request, exc: ResourceNotFoundError) -> JSONResponse:
        return JSONResponse({"detail": localized_message(request, exc)}, status_code=404)

    @application.exception_handler(ResourceLockedError)
    def locked(request: Request, exc: ResourceLockedError) -> JSONResponse:
        return JSONResponse({"detail": localized_message(request, exc)}, status_code=403)

    @application.exception_handler(AuthError)
    @application.exception_handler(EconomyError)
    def bad_request(request: Request, exc: LocalizedError) -> JSONResponse:
        return JSONResponse({"detail": localized_message(request, exc)}, status_code=400)

    @application.exception_handler(RequestValidationError)
    def invalid_request(request: Request, exc: RequestValidationError) -> JSONResponse:
        logger.info("invalid request %s %s: %s", request.method, request.url.path, exc.errors())
        language = pick_language(request.cookies.get(LANG_COOKIE))
        return JSONResponse(
            {"detail": translate(language, "common.validation_error")}, status_code=422
        )

    @application.middleware("http")
    async def log_unhandled_errors(request: Request, call_next):
        try:
            return await call_next(request)
        except Exception:
            user_id = Auth.read_session(request.cookies.get(COOKIE))
            logger.exception(
                "failure %s %s, user %s", request.method, request.url.path, user_id or "guest"
            )
            language = pick_language(request.cookies.get(LANG_COOKIE))
            return JSONResponse(
                {"detail": translate(language, "common.server_error")}, status_code=500
            )

    @application.get(f"{base}/health", tags=["service"], response_model=HealthOut)
    def health() -> HealthOut:
        return HealthOut(status="ok", version=__version__, ai=settings.ai_enabled)

    @application.get(f"{base}/", tags=["service"], include_in_schema=False)
    def service_info() -> dict[str, str]:
        """Identify the API without serving any frontend assets."""
        return {
            "service": "CodeHogwarts API",
            "version": __version__,
            "docs": f"{base}/hog/docs",
            "health": f"{base}/health",
        }

    return application


app = create_app()
