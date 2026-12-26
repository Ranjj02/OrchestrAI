import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError

from app.api import api_router
from app.config import settings
from app.database import db, ensure_indexes
from app.frontend import mount_frontend
from app.observability import RequestMiddleware, configure_logging
from app.services.llm import GeminiLLM
from app.worker import Worker

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI):
    configure_logging()
    if not settings.GEMINI_API_KEY:
        logger.warning("GEMINI_API_KEY is not set. Research will fail until it is.")
    try:
        await ensure_indexes()
    except PyMongoError as exc:
        logger.error("MongoDB is not available yet: %s", str(exc)[:300])
    worker = Worker(application.state.llm) if settings.RUN_WORKER else None
    if worker:
        worker.start()
    yield
    if worker:
        await worker.stop()
    await db.close()


async def database_error(request: Request, exc: PyMongoError) -> JSONResponse:
    logger.error("Database error: %s", str(exc)[:500])
    return JSONResponse(
        {"detail": "The database is not reachable. Check that MongoDB is running, then try again."},
        status_code=503,
    )


def create_application() -> FastAPI:
    """
    Factory function to initialize and configure the FastAPI application.
    """
    application = FastAPI(
        title=settings.TITLE,
        version=settings.VERSION,
        debug=settings.DEBUG,
        lifespan=lifespan,
    )
    application.state.llm = GeminiLLM()
    application.add_exception_handler(PyMongoError, database_error)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.add_middleware(RequestMiddleware)

    # API routes live under /api so they never clash with the website's own
    # pages (/analytics exists in both).
    application.include_router(api_router, prefix="/api")

    # Everything else is the React website. Must come last.
    mount_frontend(application)

    return application


app = create_application()
