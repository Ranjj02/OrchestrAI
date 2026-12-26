from fastapi import APIRouter

from app.api.endpoints import (
    root,
    health,
    research,
    history,
    analytics,
)

api_router = APIRouter()

api_router.include_router(root.router)
api_router.include_router(health.router)
api_router.include_router(research.router)
api_router.include_router(history.router)
api_router.include_router(analytics.router)