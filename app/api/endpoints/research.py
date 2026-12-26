import asyncio
import json
import re
import time
from typing import Any, Dict, Literal, Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import Response, StreamingResponse
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.agents import FollowUpAgent
from app.auth.service import audit, current_user, rate_limit
from app.config import settings
from app.database import db, now
from app.jobs import store
from app.schemas import AskRequest, ClarifyRequest, PlanDecision, ResearchRequest
from app.services.evidence import usable
from app.services.llm import LLMError, Usage
from app.services.pdf_service import PDFService
from app.services.sources import SourceRegistry, clean_citations

router = APIRouter(prefix="/research", tags=["Research"])

INTERNAL = {"user_id", "lease_owner", "lease_expires", "idempotency_key", "gap_tasks",
            "cancel_requested", "assessed", "runs"}
SUMMARY = {"query": 1, "status": 1, "stage": 1, "created_at": 1, "finished_at": 1,
           "duration_ms": 1, "industry": 1, "error": 1, "evidence.score": 1,
           "usage.total_tokens": 1}


def _public(document: Dict[str, Any]) -> Dict[str, Any]:
    result = {k: v for k, v in document.items() if k not in INTERNAL and k != "_id"}
    return jsonable_encoder({"id": str(document["_id"]), **result})


async def _job(job_id: str, user: Dict[str, Any], projection=None) -> Dict[str, Any]:
    """The user's own job. Someone else's looks exactly like a missing one."""
    job = ObjectId.is_valid(job_id) and await db["research_jobs"].find_one(
        {"_id": ObjectId(job_id), "user_id": user["id"]}, projection
    )
    if not job:
        raise HTTPException(404, "Report not found.")
    return job


async def _check_quota(user: Dict[str, Any]) -> None:
    active = await db["research_jobs"].count_documents(
        {"user_id": user["id"], "status": {"$in": store.ACTIVE}}
    )
    if active >= settings.MAX_ACTIVE_JOBS_PER_USER:
        raise HTTPException(429, "Wait until your current research is finished.")
    await rate_limit(
        f"research:{user['id']}", settings.RESEARCH_DAILY_LIMIT, 86400,
        "You reached the daily research limit.",
    )


async def _requeue(job: Dict[str, Any], fields: Dict[str, Any], event: str) -> Dict[str, Any]:
    if not await store.requeue(job, fields, event):
        raise HTTPException(409, "The research has moved on. Reload the page.")
    return {"id": str(job["_id"]), "status": store.QUEUED}


async def _profile(user: Dict[str, Any]) -> Dict[str, str]:
    stored = await db["users"].find_one({"_id": ObjectId(user["id"])}, {"profile": 1})
    return {k: v for k, v in (stored.get("profile") or {}).items() if v}


@router.post("", status_code=202)
async def start(
    body: ResearchRequest, user=Depends(current_user),
    idempotency_key: Optional[str] = Header(None, max_length=100),
):
    """Queue a research job and return at once. Sending it twice starts it once."""
    query = " ".join(body.query.split())
    same = [{"query": query, "status": {"$in": store.ACTIVE}}]
    if idempotency_key:
        same.append({"idempotency_key": idempotency_key})
    existing = await db["research_jobs"].find_one({"user_id": user["id"], "$or": same})
    if existing:
        return {"id": str(existing["_id"]), "status": existing["status"]}

    file_ids = list(dict.fromkeys(body.file_ids))
    if file_ids and await db["files"].count_documents({
        "_id": {"$in": [ObjectId(i) for i in file_ids if ObjectId.is_valid(i)]}, "user_id": user["id"],
    }) != len(file_ids):
        raise HTTPException(404, "One of the files no longer exists.")
    await _check_quota(user)
    job = store.new_job(
        user["id"], query, body.review_plan, idempotency_key, file_ids=file_ids,
        profile=await _profile(user) if body.use_profile else {},
    )
    try:
        await db["research_jobs"].insert_one(job)
    except DuplicateKeyError:
        job = await db["research_jobs"].find_one(
            {"user_id": user["id"], "idempotency_key": idempotency_key}
        )
    return {"id": str(job["_id"]), "status": job["status"]}


@router.get("")
async def list_research(
    user=Depends(current_user),
    page: int = Query(1, ge=1, le=10_000),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[Literal["active", "waiting", "completed", "partial", "failed", "cancelled",
                             "reports"]] = None,
    search: str = Query("", max_length=200),
):
    query: Dict[str, Any] = {"user_id": user["id"]}
    groups = {"active": store.ACTIVE, "waiting": store.WAITING,
              "reports": [store.COMPLETED, store.PARTIAL]}
    if status:
        query["status"] = {"$in": groups.get(status, [status])}
    if search.strip():
        query["query"] = {"$regex": re.escape(search.strip()), "$options": "i"}
    total = await db["research_jobs"].count_documents(query)
    items = await db["research_jobs"].find(query, SUMMARY).sort("created_at", -1) \
        .skip((page - 1) * page_size).limit(page_size).to_list()
    return {"items": [_public(i) for i in items], "total": total,
            "page": page, "page_size": page_size}


@router.get("/{job_id}")
async def detail(job_id: str, user=Depends(current_user)):
    job = await _job(job_id, user)
    tasks = await store.get_tasks(job["_id"])
    for task in tasks:
        task["_id"] = task["task_id"]
    return {
        **_public(job),
        "tasks": [_public({k: v for k, v in t.items() if k != "job_id"}) for t in tasks],
        "sources": jsonable_encoder(await store.get_sources(job["_id"])),
    }


@router.get("/{job_id}/events")
async def events(job_id: str, request: Request, user=Depends(current_user)):
    """Live progress as Server-Sent Events: a snapshot whenever something changes."""
    job = await _job(job_id, user, {"_id": 1})

    async def stream():
        last, quiet = None, 0
        # Closed after 10 minutes; the browser reconnects and is checked again
        end = time.monotonic() + 600
        while time.monotonic() < end and not await request.is_disconnected():
            try:
                current = await db["research_jobs"].find_one(
                    {"_id": job["_id"]},
                    {"status": 1, "stage": 1, "events": 1, "usage": 1, "error": 1, "duration_ms": 1},
                )
                tasks = await db["agent_tasks"].find(
                    {"job_id": job["_id"]}, {"output": 0, "job_id": 0, "user_id": 0}
                ).sort("order", 1).to_list()
            except PyMongoError:
                await asyncio.sleep(3)
                continue
            if current is None:
                return
            for task in tasks:
                task["_id"] = task["task_id"]
            message = json.dumps({**_public(current), "tasks": [_public(t) for t in tasks]})
            if message != last:
                yield f"data: {message}\n\n"
                last, quiet = message, 0
            elif quiet >= 15:
                yield ": still here\n\n"  # keeps proxies from closing the connection
                quiet = 0
            if current["status"] not in store.ACTIVE:
                return
            quiet += 1
            await asyncio.sleep(1)

    return StreamingResponse(
        stream(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"}
    )


@router.post("/{job_id}/clarify", status_code=202)
async def clarify(job_id: str, body: ClarifyRequest, user=Depends(current_user)):
    job = await _job(job_id, user)
    if job["status"] != store.NEEDS_CLARIFICATION:
        raise HTTPException(409, "This research is not waiting for an answer.")
    return await _requeue(job, {
        "clarification": body.answer,
        "query": f"{job['original_query']} (Clarification: {body.answer})",
    }, "You answered the questions")


@router.post("/{job_id}/plan", status_code=202)
async def decide_plan(job_id: str, body: PlanDecision, user=Depends(current_user)):
    job = await _job(job_id, user)
    if job["status"] != store.AWAITING_APPROVAL:
        raise HTTPException(409, "This plan is not waiting for approval.")
    if body.approved:
        return await _requeue(job, {"plan_approved": True}, "You approved the plan")
    if not body.feedback:
        raise HTTPException(422, "Say what should change in the plan.")
    return await _requeue(job, {"plan_feedback": body.feedback}, "You asked for a different plan")


@router.post("/{job_id}/cancel", status_code=202)
async def cancel(job_id: str, user=Depends(current_user)):
    job = await _job(job_id, user, {"_id": 1})
    at = now()
    # Not being worked on: cancel right here. Otherwise ask the worker to stop.
    idle = await db["research_jobs"].update_one(
        {"_id": job["_id"], "status": {"$in": [store.QUEUED, *store.WAITING]}},
        {"$set": {"status": store.CANCELLED, "stage": "done", "finished_at": at, "updated_at": at},
         "$push": {"events": {"at": at, "message": "Cancelled"}}},
    )
    if idle.modified_count == 0:
        await db["research_jobs"].update_one(
            {"_id": job["_id"], "status": store.RUNNING}, {"$set": {"cancel_requested": True}}
        )
    return {"id": job_id}


@router.post("/{job_id}/retry", status_code=202)
async def retry(job_id: str, user=Depends(current_user)):
    """Continue a failed, cancelled or partial job. Finished tasks are kept."""
    job = await _job(job_id, user)
    if job["status"] not in (store.FAILED, store.CANCELLED, store.PARTIAL):
        raise HTTPException(409, "Only unfinished research can be retried.")
    await _check_quota(user)
    await db["agent_tasks"].update_many(
        {"job_id": job["_id"], "status": {"$in": ["failed", "running"]}},
        {"$set": {"status": "pending", "error": None, "attempts": 0}},
    )
    usage = Usage.from_dict(job.get("usage"))
    usage.base_calls, usage.base_tokens = usage.calls, usage.tokens
    return await _requeue(job, {"usage": usage.to_dict(), "imported": False}, "You retried the research")


@router.post("/{job_id}/recheck", status_code=202)
async def recheck(job_id: str, user=Depends(current_user)):
    """Research the same question again and say what changed. The old report is kept."""
    old = await _job(job_id, user)
    if not old.get("report") or old["status"] in store.ACTIVE:
        raise HTTPException(409, "The report is not ready yet.")
    running = await db["research_jobs"].find_one(
        {"user_id": user["id"], "previous_id": job_id, "status": {"$in": store.ACTIVE}}
    )
    if running:
        return {"id": str(running["_id"]), "status": running["status"]}
    await _check_quota(user)
    job = store.new_job(
        user["id"], old["query"], False, None, previous_id=job_id,
        original_query=old["original_query"], file_ids=old.get("file_ids", []),
        profile=await _profile(user) if old.get("profile") else {},
        **({"clarification": old["clarification"]} if old.get("clarification") else {}),
    )
    await db["research_jobs"].insert_one(job)
    return {"id": str(job["_id"]), "status": job["status"]}


@router.post("/{job_id}/ask")
async def ask(job_id: str, body: AskRequest, request: Request, user=Depends(current_user)):
    """Ask a question about a finished report."""
    job = await _job(job_id, user)
    if job["status"] not in (store.COMPLETED, store.PARTIAL):
        raise HTTPException(409, "The report is not ready yet.")
    await rate_limit(f"ask:{user['id']}", 60, 3600, "Too many questions. Try again later.")
    sources = SourceRegistry(await store.get_sources(job["_id"]))
    results = [
        {"agent": t["agent"], "title": t["title"], **usable(t["output"])}
        for t in await store.get_tasks(job["_id"]) if t["status"] == "completed"
    ]
    followups = job.get("followups", [])
    usage = Usage()
    try:
        answer = await FollowUpAgent(request.app.state.llm).answer(
            body.question, job["query"], job["report"], results, sources.listing(),
            [{"question": f["question"], "answer": f["answer"]} for f in followups[-5:]], usage,
        )
    except LLMError as exc:
        raise HTTPException(503, str(exc))
    entry = {
        "question": body.question, "answer": clean_citations(answer.answer, sources.ids),
        "answered_from_report": answer.answered_from_report, "at": now(),
    }
    await db["research_jobs"].update_one({"_id": job["_id"]}, {
        "$push": {"followups": {"$each": [entry], "$slice": -50}},
        "$inc": {"usage.calls": usage.calls, "usage.input_tokens": usage.input_tokens,
                 "usage.output_tokens": usage.output_tokens, "usage.total_tokens": usage.tokens,
                 "usage.by_agent.follow_up": usage.tokens},
    })
    return jsonable_encoder(entry)


@router.get("/{job_id}/pdf")
async def pdf(job_id: str, user=Depends(current_user)):
    job = await _job(job_id, user)
    if not job.get("report"):
        raise HTTPException(409, "The report is not ready yet.")
    content = await asyncio.to_thread(
        PDFService.generate_report, job, await store.get_sources(job["_id"])
    )
    name = re.sub(r"[^A-Za-z0-9]+", "_", job["original_query"]).strip("_")[:80] or "report"
    return Response(content, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{name}.pdf"'})


@router.delete("/{job_id}", status_code=204)
async def delete(job_id: str, request: Request, user=Depends(current_user)):
    job = await _job(job_id, user, {"_id": 1})
    await store.delete_jobs([job["_id"]])
    await audit("report_deleted", user["id"], request, job_id=job_id)
