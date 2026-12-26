import asyncio
import base64
import hashlib
import hmac
import logging
import secrets
from datetime import timedelta
from typing import Any, Dict, Optional

from bson import ObjectId
from fastapi import HTTPException, Request, Response
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.config import settings
from app.database import db, now

logger = logging.getLogger(__name__)
COOKIE = "orchestrai_session"
_SCRYPT = {"n": 2 ** 15, "r": 8, "p": 1, "maxmem": 64 * 1024 * 1024}


# --- passwords --------------------------------------------------------------

def _hash(password: str, salt: bytes) -> str:
    digest = hashlib.scrypt(password.encode(), salt=salt, **_SCRYPT)
    return f"{base64.b64encode(salt).decode()}${base64.b64encode(digest).decode()}"


async def hash_password(password: str) -> str:
    return await asyncio.to_thread(_hash, password, secrets.token_bytes(16))


_DUMMY = _hash("no such user", b"0" * 16)


async def verify_password(password: str, stored: Optional[str]) -> bool:
    """Takes as long for an unknown user as for a known one."""
    target = stored or _DUMMY
    salt = base64.b64decode(target.split("$")[0])
    actual = await asyncio.to_thread(_hash, password, salt)
    return hmac.compare_digest(actual, target) and stored is not None


# --- sessions ---------------------------------------------------------------

def _token_id(token: str) -> str:
    # Only a hash is stored: a leaked database does not contain usable sessions
    return hashlib.sha256(token.encode()).hexdigest()


async def start_session(user: Dict[str, Any], response: Response) -> None:
    token = secrets.token_urlsafe(32)
    lifetime = timedelta(days=settings.SESSION_DAYS)
    await db["sessions"].insert_one({
        "_id": _token_id(token), "user_id": str(user["_id"]),
        "created_at": now(), "expires_at": now() + lifetime,
    })
    response.set_cookie(
        COOKIE, token, max_age=int(lifetime.total_seconds()), path="/",
        httponly=True, samesite="lax", secure=settings.COOKIE_SECURE,
    )


async def end_session(request: Request, response: Response) -> None:
    token = request.cookies.get(COOKIE)
    if token:
        await db["sessions"].delete_one({"_id": _token_id(token)})
    response.delete_cookie(COOKIE, path="/")


async def current_user(request: Request) -> Dict[str, Any]:
    """Dependency for every endpoint that needs a signed-in user."""
    token = request.cookies.get(COOKIE)
    session = token and await db["sessions"].find_one(
        {"_id": _token_id(token), "expires_at": {"$gt": now()}}
    )
    user = session and await db["users"].find_one({"_id": ObjectId(session["user_id"])})
    if not user:
        raise HTTPException(401, "Please sign in.")
    return {"id": str(user["_id"]), "email": user["email"], "created_at": user["created_at"]}


# --- abuse protection -------------------------------------------------------

async def rate_limit(name: str, limit: int, seconds: int, message: str) -> None:
    """Fixed window, counted in MongoDB so that it holds across several servers."""
    window = int(now().timestamp()) // seconds
    key = hashlib.sha256(f"{name}:{window}".encode()).hexdigest()
    update = {
        "$inc": {"count": 1},
        "$setOnInsert": {"expires_at": now() + timedelta(seconds=seconds)},
    }
    try:
        counter = await db["rate_limits"].find_one_and_update(
            {"_id": key}, update, upsert=True, return_document=ReturnDocument.AFTER
        )
    except DuplicateKeyError:  # two first requests at the same moment
        counter = await db["rate_limits"].find_one_and_update(
            {"_id": key}, update, return_document=ReturnDocument.AFTER
        )
    if counter and counter["count"] > limit:
        raise HTTPException(429, message)


async def audit(action: str, user_id: str | None, request: Request, **details: Any) -> None:
    await db["audit_logs"].insert_one({
        "action": action, "user_id": user_id, "at": now(),
        "ip": request.client.host if request.client else None, **details,
    })


# --- reports from before accounts existed -----------------------------------

async def adopt_old_reports(user_id: str) -> int:
    """
    Copy reports of the first version, which had no owner, to the first account
    that is created. The old collection is left untouched.
    """
    try:
        await db["meta"].insert_one({"_id": "old_reports", "user_id": user_id, "at": now()})
    except DuplicateKeyError:
        return 0
    count = 0
    async for old in db["research_history"].find():
        result = old.get("result") or {}
        report = (result.get("report") or {}).get("data") or None
        at = old.get("timestamp") or now()
        ok = old.get("status") == "completed" and bool(report)
        await db["research_jobs"].replace_one({"_id": old["_id"]}, {
            "user_id": user_id, "query": old.get("query", ""), "original_query": old.get("query", ""),
            "status": "completed" if ok else "failed", "stage": "done", "report": report,
            "error": None if ok else (old.get("error") or "This research failed."),
            "imported": True, "industry": "Other", "assumptions": [], "contradictions": [],
            "events": [], "review_plan": False, "plan_approved": True, "gap_rounds": 0, "runs": 0,
            "created_at": at, "queued_at": at, "updated_at": now(), "finished_at": at,
        }, upsert=True)
        count += 1
    return count
