import logging

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pymongo.errors import DuplicateKeyError

from app.auth.service import (
    adopt_old_reports,
    audit,
    current_user,
    end_session,
    hash_password,
    rate_limit,
    start_session,
    verify_password,
)
from app.config import settings
from app.database import db, now
from app.schemas import Credentials, PasswordChange

router = APIRouter(prefix="/auth", tags=["Accounts"])
logger = logging.getLogger(__name__)
SLOW_DOWN = "Too many attempts. Wait a few minutes and try again."


def _ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.post("/register", status_code=201)
async def register(body: Credentials, request: Request, response: Response):
    if not settings.ALLOW_REGISTRATION:
        raise HTTPException(403, "New accounts are turned off.")
    await rate_limit(f"register:{_ip(request)}", 10, 3600, SLOW_DOWN)
    user = {
        "email": body.email, "password": await hash_password(body.password), "created_at": now(),
    }
    try:
        user["_id"] = (await db["users"].insert_one(user)).inserted_id
    except DuplicateKeyError:
        raise HTTPException(409, "An account with this email already exists.")
    user_id = str(user["_id"])
    await audit("register", user_id, request)
    imported = await adopt_old_reports(user_id)
    if imported:
        logger.info("Imported %d earlier reports", imported)
    await start_session(user, response)
    return {"id": user_id, "email": body.email, "imported_reports": imported}


@router.post("/login")
async def login(body: Credentials, request: Request, response: Response):
    await rate_limit(f"login-ip:{_ip(request)}", 30, 900, SLOW_DOWN)
    await rate_limit(f"login-email:{body.email}", 10, 900, SLOW_DOWN)
    user = await db["users"].find_one({"email": body.email})
    if not await verify_password(body.password, user and user["password"]):
        await audit("login_failed", user and str(user["_id"]), request)
        raise HTTPException(401, "Wrong email or password.")
    await start_session(user, response)
    await audit("login", str(user["_id"]), request)
    return {"id": str(user["_id"]), "email": user["email"]}


@router.post("/logout", status_code=204)
async def logout(request: Request, response: Response):
    await end_session(request, response)


@router.get("/me")
async def me(user=Depends(current_user)):
    return user


@router.post("/password", status_code=204)
async def change_password(
    body: PasswordChange, request: Request, response: Response, user=Depends(current_user)
):
    await rate_limit(f"password:{user['id']}", 10, 900, SLOW_DOWN)
    stored = await db["users"].find_one({"_id": ObjectId(user["id"])})
    if not await verify_password(body.current_password, stored["password"]):
        raise HTTPException(403, "The current password is wrong.")
    await db["users"].update_one(
        {"_id": stored["_id"]}, {"$set": {"password": await hash_password(body.new_password)}}
    )
    # Sign out everywhere else
    await db["sessions"].delete_many({"user_id": user["id"]})
    await start_session(stored, response)
    await audit("password_changed", user["id"], request)
