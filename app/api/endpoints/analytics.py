from fastapi import APIRouter

from app.schemas.analytics_response import AnalyticsResponse
from app.services.analytics_service import AnalyticsService

router = APIRouter()


@router.get(
    "/analytics",
    response_model=AnalyticsResponse,
    tags=["Analytics"],
)
async def get_analytics():
    """
    Return analytics calculated from research history.
    """
    return AnalyticsService.get_analytics()