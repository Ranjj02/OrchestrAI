from fastapi import APIRouter, Depends

from app.auth.service import current_user
from app.services.analytics_service import get_analytics

router = APIRouter()


@router.get("/analytics", tags=["Analytics"])
async def analytics(user=Depends(current_user)):
    """Figures calculated from the signed-in user's own research."""
    return await get_analytics(user["id"])
