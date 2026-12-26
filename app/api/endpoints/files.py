import asyncio
from pathlib import PurePosixPath

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request
from starlette.datastructures import UploadFile

from app.auth.service import audit, current_user, rate_limit
from app.config import settings
from app.database import db, now
from app.services.files import UnreadableFile, extract

router = APIRouter(prefix="/files", tags=["Files"])


def _public(file: dict) -> dict:
    return {"id": str(file["_id"]), "name": file["name"], "size": file["size"],
            "created_at": file["created_at"]}


@router.get("")
async def list_files(user=Depends(current_user)):
    files = await db["files"].find({"user_id": user["id"]}, {"parts": 0}).sort("created_at", -1).to_list()
    return [_public(f) for f in files]


@router.post("", status_code=201)
async def add_file(request: Request, user=Depends(current_user)):
    """Only the text of a file is kept, not the file itself."""
    limit = settings.MAX_FILE_MB * 1_000_000
    too_large = HTTPException(413, f"The file is larger than {settings.MAX_FILE_MB} MB.")
    # Checked before the body is read
    length = request.headers.get("content-length", "")
    if not length.isdigit():
        raise HTTPException(411, "The size of the upload is missing.")
    if int(length) > limit + 10_000:
        raise too_large
    if await db["files"].count_documents({"user_id": user["id"]}) >= settings.MAX_FILES_PER_USER:
        raise HTTPException(409, f"You can keep {settings.MAX_FILES_PER_USER} files. Delete one first.")
    await rate_limit(f"files:{user['id']}", 60, 3600, "Too many uploads. Try again later.")

    async with request.form(max_files=1, max_fields=1) as form:
        upload = form.get("file")
        if not isinstance(upload, UploadFile):
            raise HTTPException(422, "Choose a file.")
        name = PurePosixPath((upload.filename or "file").replace("\\", "/")).name[-120:]
        content = await upload.read()
    if len(content) > limit:
        raise too_large
    try:
        parts = await asyncio.wait_for(asyncio.to_thread(extract, name, content), 60)
    except UnreadableFile as exc:
        raise HTTPException(422, str(exc))
    except TimeoutError:
        raise HTTPException(422, "This file takes too long to read.")
    file = {"user_id": user["id"], "name": name, "size": len(content), "parts": parts,
            "created_at": now()}
    file["_id"] = (await db["files"].insert_one(file)).inserted_id
    return _public(file)


@router.delete("/{file_id}", status_code=204)
async def delete_file(file_id: str, request: Request, user=Depends(current_user)):
    result = ObjectId.is_valid(file_id) and await db["files"].delete_one(
        {"_id": ObjectId(file_id), "user_id": user["id"]}
    )
    if not result or result.deleted_count == 0:
        raise HTTPException(404, "File not found.")
    await audit("file_deleted", user["id"], request, file_id=file_id)
