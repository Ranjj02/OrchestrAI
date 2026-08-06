from fastapi import APIRouter

router = APIRouter()


@router.get("/", summary="Root Endpoint")
async def root():
    """
    Root status endpoint returning service confirmation message.
    """
    return {"message": "OrchestrAI Backend Running"}
