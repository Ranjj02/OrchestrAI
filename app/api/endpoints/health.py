import hmac

from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app.config import settings
from app.database import db

router = APIRouter(tags=["Monitoring"])


@router.get("/health")
async def health():
    """The process is running."""
    return {"status": "healthy"}


@router.get("/ready")
async def ready():
    """The database is reachable too. Answers 503 if it is not."""
    await db.ping()
    return {"status": "ready", "gemini_key_set": bool(settings.GEMINI_API_KEY)}


@router.get("/metrics", include_in_schema=False)
async def metrics(authorization: str = Header("")):
    expected = f"Bearer {settings.METRICS_TOKEN}"
    if not settings.METRICS_TOKEN or not hmac.compare_digest(
        authorization.encode(), expected.encode()
    ):
        raise HTTPException(404, "Not Found")
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
