import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import MAX_UPLOAD_BYTES, get_settings
from app.core.errors import AppError, FileTooLarge
from app.database import SessionLocal
from app.routers import auth, documents, shares, users
from app.routers import ai as ai_router
from app.routers import presence as presence_router
from app.routers import versions as versions_router
from app.routers import projects as projects_router
from app.services.seed import seed_demo

logger = logging.getLogger("ajaia")


def error_response(status_code: int, code: str, message: str, details: dict | None = None) -> JSONResponse:
    body = {"error": {"code": code, "message": message, "details": details or {}}}
    return JSONResponse(status_code=status_code, content=jsonable_encoder(body))


@asynccontextmanager
async def lifespan(_: FastAPI):
    if get_settings().seed_demo:
        async with SessionLocal() as session:
            await seed_demo(session)
        logger.info("Demo data seeded")
    yield


app = FastAPI(
    title="Ajaia Docs API",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
    lifespan=lifespan,
)


IMPORT_PATH = "/api/documents/import"
MAX_IMPORT_REQUEST_BYTES = MAX_UPLOAD_BYTES + 64 * 1024  # file + multipart overhead


class ImportSizeLimitMiddleware:
    """Reject oversized import uploads from Content-Length before the multipart body is parsed.

    FastAPI parses form bodies before dependencies run, so this must be middleware.
    Requests without Content-Length (chunked) are still capped by the importer's chunked read.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"] == IMPORT_PATH and scope["method"] == "POST":
            length = dict(scope["headers"]).get(b"content-length")
            if length is not None and (not length.isdigit() or int(length) > MAX_IMPORT_REQUEST_BYTES):
                error = FileTooLarge(details={"max_bytes": MAX_UPLOAD_BYTES})
                response = error_response(error.status_code, error.code, error.message, error.details)
                return await response(scope, receive, send)
        await self.app(scope, receive, send)


app.add_middleware(ImportSizeLimitMiddleware)


@app.exception_handler(AppError)
async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
    return error_response(exc.status_code, exc.code, exc.message, exc.details)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    errors = [{"loc": list(e.get("loc", [])), "msg": e.get("msg"), "type": e.get("type")} for e in exc.errors()]
    return error_response(422, "VALIDATION_ERROR", "Request validation failed", {"errors": errors})


_HTTP_CODES = {401: "UNAUTHORIZED", 403: "FORBIDDEN", 404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}


@app.exception_handler(StarletteHTTPException)
async def handle_http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    return error_response(exc.status_code, _HTTP_CODES.get(exc.status_code, "HTTP_ERROR"), str(exc.detail))


@app.exception_handler(Exception)
async def handle_unexpected(_: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error", exc_info=exc)
    return error_response(500, "INTERNAL_ERROR", "Something went wrong")


api = APIRouter(prefix="/api")


@api.get("/health", tags=["health"])
async def health() -> dict:
    return {"status": "ok"}


for module in (auth, users, documents, shares):
    api.include_router(module.router)
api.include_router(ai_router.router)
api.include_router(presence_router.router)
api.include_router(versions_router.router)
api.include_router(projects_router.router)
app.include_router(api)


def mount_spa(static_dir: str | None) -> None:
    """Serve the built frontend (single-image deploy) with an index.html fallback."""
    if not static_dir or not Path(static_dir).is_dir():
        return
    root = Path(static_dir).resolve()
    if (root / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=root / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa(full_path: str):
        if full_path == "api" or full_path.startswith("api/"):
            return error_response(404, "NOT_FOUND", "Not Found")
        candidate = (root / full_path).resolve()
        if full_path and candidate.is_file() and candidate.is_relative_to(root):
            return FileResponse(candidate)
        return FileResponse(root / "index.html")


mount_spa(get_settings().static_dir)
