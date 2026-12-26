from fastapi import APIRouter

from app.api.endpoints import analytics, auth, files, health, profile, research, root

api_router = APIRouter()

api_router.include_router(root.router)
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(files.router)
api_router.include_router(research.router)
api_router.include_router(analytics.router)
