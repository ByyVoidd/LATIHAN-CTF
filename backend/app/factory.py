import logging
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api import auth, challenges, meta, progress, scoreboard
from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.db.session import Database
from app.services.platform_config import load_platform_config

logger = logging.getLogger("lks_ctf")


def _error_body(code: str, message: str, details=None) -> dict:
    error: dict = {"code": code, "message": message}
    if details is not None:
        error["details"] = details
    return {"error": error}


def create_app(settings: Settings | None = None, database: Database | None = None) -> FastAPI:
    settings = settings or get_settings()
    platform = load_platform_config()
    db = database or Database(settings.sqlalchemy_database_url)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        db.dispose()

    is_production = settings.app_env == "production"
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        docs_url=None if is_production else "/docs",
        redoc_url=None,
        openapi_url=None if is_production else "/openapi.json",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.platform = platform
    app.state.db = db

    allowed_origins = {settings.frontend_origin.rstrip("/")}

    @app.middleware("http")
    async def security_and_origin_middleware(request: Request, call_next):
        if request.method.upper() not in {"GET", "HEAD", "OPTIONS"}:
            origin = request.headers.get("origin")
            referer = request.headers.get("referer")
            candidate = origin
            if not candidate and referer:
                parts = urlsplit(referer)
                if parts.scheme and parts.netloc:
                    candidate = f"{parts.scheme}://{parts.netloc}"
            if candidate and candidate.rstrip("/") not in allowed_origins:
                return JSONResponse(
                    status_code=403,
                    content=_error_body("INVALID_ORIGIN", "Origin request tidak diizinkan."),
                )

        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        if request.url.path.startswith("/api/"):
            response.headers.setdefault(
                "Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'"
            )
        if request.url.path.startswith("/api/auth"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=sorted(allowed_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    @app.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_body(exc.code, exc.message, exc.details),
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
        details = []
        for error in exc.errors():
            loc = ".".join(str(part) for part in error.get("loc", ()) if part not in {"body", "query", "path"})
            details.append({"field": loc or "request", "message": error.get("msg", "Nilai tidak valid.")})
        return JSONResponse(
            status_code=422,
            content=_error_body("VALIDATION_ERROR", "Input tidak valid.", details),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = "NOT_FOUND" if exc.status_code == 404 else "HTTP_ERROR"
        message = "Sumber daya tidak ditemukan." if exc.status_code == 404 else str(exc.detail)
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_body(code, message),
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error on %s %s", request.method, request.url.path, exc_info=exc)
        return JSONResponse(
            status_code=500,
            content=_error_body("INTERNAL_ERROR", "Terjadi kesalahan internal pada server."),
        )

    @app.get("/", include_in_schema=False)
    def root() -> dict:
        return {
            "name": settings.app_name,
            "health": "/api/health",
            "meta": "/api/meta",
            "docs": None if is_production else "/docs",
        }

    for router in (meta.router, auth.router, challenges.router, progress.router, scoreboard.router):
        app.include_router(router, prefix="/api")

    return app
