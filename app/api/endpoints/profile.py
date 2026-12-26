from bson import ObjectId
from fastapi import APIRouter, Depends

from app.auth.service import current_user
from app.database import db
from app.schemas import BusinessProfile

router = APIRouter(prefix="/profile", tags=["Accounts"])


@router.get("")
async def read(user=Depends(current_user)) -> BusinessProfile:
    stored = await db["users"].find_one({"_id": ObjectId(user["id"])}, {"profile": 1})
    return BusinessProfile(**(stored.get("profile") or {}))


@router.put("")
async def save(body: BusinessProfile, user=Depends(current_user)) -> BusinessProfile:
    await db["users"].update_one({"_id": ObjectId(user["id"])}, {"$set": {"profile": body.model_dump()}})
    return body
