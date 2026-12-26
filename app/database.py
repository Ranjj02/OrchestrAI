import asyncio
import functools
import logging
from datetime import datetime, timezone

import certifi
from pymongo import ASCENDING, DESCENDING, TEXT, AsyncMongoClient
from pymongo.errors import AutoReconnect, ConnectionFailure

from app.config import settings

logger = logging.getLogger(__name__)


def _client_options(uri: str) -> dict:
    options = {
        "tz_aware": True,
        "serverSelectionTimeoutMS": 5000,
        "connectTimeoutMS": 10000,
        "socketTimeoutMS": 30000,
        "retryReads": True,
        "retryWrites": True,
    }
    uses_tls = uri.startswith("mongodb+srv://") or "tls=true" in uri or "ssl=true" in uri
    if uses_tls and "tlsCAFile" not in uri:
        # The CA store that ships with Python on Windows and macOS is often
        # incomplete, which shows up as an SSL handshake error with Atlas.
        options["tlsCAFile"] = certifi.where()
    return options


class Database:
    """Connects on first use, so the API can start while MongoDB is down."""

    def __init__(self) -> None:
        self._client: AsyncMongoClient | None = None

    @property
    def client(self) -> AsyncMongoClient:
        if self._client is None:
            self._client = AsyncMongoClient(
                settings.MONGODB_URI, **_client_options(settings.MONGODB_URI)
            )
        return self._client

    def __getitem__(self, name: str):
        return self.client[settings.DATABASE_NAME][name]

    async def ping(self) -> None:
        await self.client.admin.command("ping")

    async def close(self) -> None:
        if self._client is not None:
            await self._client.close()
            self._client = None


db = Database()


def now() -> datetime:
    return datetime.now(timezone.utc)


def db_retry(func):
    """
    Ride out a temporary MongoDB disconnection. Only for operations that are
    safe to repeat.
    """

    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        delay = 0.5
        for attempt in range(5):
            try:
                return await func(*args, **kwargs)
            except (AutoReconnect, ConnectionFailure):
                if attempt == 4:
                    raise
                logger.warning("MongoDB unavailable, retrying in %.1fs", delay)
                await asyncio.sleep(delay)
                delay *= 2

    return wrapper


async def ensure_indexes() -> None:
    await db["users"].create_index("email", unique=True)
    await db["sessions"].create_index("expires_at", expireAfterSeconds=0)
    await db["sessions"].create_index("user_id")
    await db["rate_limits"].create_index("expires_at", expireAfterSeconds=0)
    await db["search_cache"].create_index("expires_at", expireAfterSeconds=0)

    jobs = db["research_jobs"]
    await jobs.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    await jobs.create_index([("status", ASCENDING), ("queued_at", ASCENDING)])
    await jobs.create_index(
        [("user_id", ASCENDING), ("idempotency_key", ASCENDING)],
        unique=True,
        partialFilterExpression={"idempotency_key": {"$type": "string"}},
    )
    await jobs.create_index([("user_id", ASCENDING), ("query", TEXT)])

    await db["agent_tasks"].create_index([("job_id", ASCENDING), ("order", ASCENDING)])
    await db["agent_tasks"].create_index("user_id")
    await db["files"].create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    await db["sources"].create_index([("job_id", ASCENDING), ("n", ASCENDING)])
    await db["audit_logs"].create_index([("user_id", ASCENDING), ("at", DESCENDING)])
