from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import api_router
from app.config import settings
from app.frontend import mount_frontend


def create_application() -> FastAPI:
    """
    Factory function to initialize and configure the FastAPI application.
    """
    application = FastAPI(
        title=settings.TITLE,
        version=settings.VERSION,
        debug=settings.DEBUG,
    )

    # Configure CORS Middleware
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Content-Disposition"]
    )

    # API routes live under /api so they never clash with the website's own
    # pages (/history and /analytics exist in both).
    application.include_router(api_router, prefix="/api")

    # Everything else is the React website. Must come last.
    mount_frontend(application)

    return application


app = create_application()
