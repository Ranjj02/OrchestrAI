from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import api_router
from app.config import settings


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

    # Include API routes
    application.include_router(api_router)

    return application


app = create_application()
