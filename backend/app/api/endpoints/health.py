from fastapi import APIRouter

router = APIRouter()


@router.get("/health", summary="Health Check Endpoint")
async def health_check():
    """
    Health check endpoint for monitoring system availability.
    """
    return {"status": "healthy"}
