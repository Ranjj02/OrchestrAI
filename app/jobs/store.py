"""
Research jobs in MongoDB. `research_jobs` holds the current state and the
report, `agent_tasks` one record per task, `sources` the pages that were used.
MongoDB is also the queue, so no extra service is needed.
"""
from datetime import timedelta
from typing import Any, Dict, List, Optional

from bson import ObjectId
from pymongo import ReturnDocument, UpdateOne

from app.config import settings
from app.database import db, db_retry, now

QUEUED = "queued"
RUNNING = "running"
NEEDS_CLARIFICATION = "needs_clarification"
AWAITING_APPROVAL = "awaiting_approval"
COMPLETED = "completed"
PARTIAL = "partial"  # a report exists, but some tasks failed
FAILED = "failed"
CANCELLED = "cancelled"

ACTIVE = [QUEUED, RUNNING]
WAITING = [NEEDS_CLARIFICATION, AWAITING_APPROVAL]
FINISHED = [COMPLETED, PARTIAL, FAILED, CANCELLED]


class LeaseLost(Exception):
    """Another worker owns this job now, or it was deleted."""


def new_job(
    user_id: str, query: str, review_plan: bool, key: Optional[str], **extra: Any
) -> Dict[str, Any]:
    at = now()
    job = {
        "user_id": user_id,
        "query": query,
        "original_query": query,
        "status": QUEUED,
        "stage": "queued",
        "review_plan": review_plan,
        "plan_approved": False,
        "assumptions": [],
        "gap_rounds": 0,
        "contradictions": [],
        "runs": 0,
        "events": [{"at": at, "message": "Research requested"}],
        "created_at": at,
        "queued_at": at,
        "updated_at": at,
        **extra,
    }
    if key:
        job["idempotency_key"] = key
    return job


# --- used by the worker ---------------------------------------------------

async def claim(owner: str) -> Optional[Dict[str, Any]]:
    """Take the oldest waiting job, or one whose worker stopped responding."""
    at = now()
    return await db["research_jobs"].find_one_and_update(
        {"$or": [
            {"status": QUEUED},
            {"status": RUNNING, "lease_expires": {"$lt": at}},
        ]},
        {
            "$set": {
                "status": RUNNING, "lease_owner": owner, "updated_at": at,
                "lease_expires": at + timedelta(seconds=settings.JOB_LEASE_SECONDS),
            },
            "$inc": {"runs": 1},
        },
        sort=[("queued_at", 1)],
        return_document=ReturnDocument.AFTER,
    )


async def renew(job_id: ObjectId, owner: str) -> bool:
    """Extend the lease. Returns True if the user asked to cancel."""
    job = await db["research_jobs"].find_one_and_update(
        {"_id": job_id, "lease_owner": owner},
        {"$set": {"lease_expires": now() + timedelta(seconds=settings.JOB_LEASE_SECONDS)}},
        projection={"cancel_requested": 1},
    )
    if job is None:
        raise LeaseLost
    return bool(job.get("cancel_requested"))


@db_retry
async def save(
    job_id: ObjectId, owner: str, fields: Dict[str, Any], event: str | None = None,
    release: bool = False,
) -> None:
    """Checkpoint. Only the worker that holds the lease may write."""
    at = now()
    update: Dict[str, Any] = {"$set": {**fields, "updated_at": at}}
    if event:
        update["$push"] = {"events": {"$each": [{"at": at, "message": event}], "$slice": -100}}
    if release:
        update["$unset"] = {"lease_owner": "", "lease_expires": "", "cancel_requested": ""}
    result = await db["research_jobs"].update_one({"_id": job_id, "lease_owner": owner}, update)
    if result.matched_count == 0:
        raise LeaseLost


@db_retry
async def add_tasks(job: Dict[str, Any], tasks: List[Dict[str, Any]], origin: str) -> None:
    """Safe to repeat: a task that already exists is left alone."""
    start = await db["agent_tasks"].count_documents({"job_id": job["_id"], "origin": {"$ne": origin}})
    await db["agent_tasks"].bulk_write([
        UpdateOne(
            {"_id": f"{job['_id']}:{task['id']}"},
            {"$setOnInsert": {
                "job_id": job["_id"], "user_id": job["user_id"], "task_id": task["id"],
                "agent": task["agent_type"], "title": task["title"],
                "description": task["description"], "priority": task["priority"],
                "depends_on": task["depends_on"], "origin": origin, "order": start + index,
                "status": "pending", "attempts": 0, "output": None, "error": None,
            }},
            upsert=True,
        )
        for index, task in enumerate(tasks)
    ])


@db_retry
async def get_tasks(job_id: ObjectId) -> List[Dict[str, Any]]:
    return await db["agent_tasks"].find({"job_id": job_id}).sort("order", 1).to_list()


@db_retry
async def save_task(task: Dict[str, Any], **fields: Any) -> None:
    task.update(fields)
    await db["agent_tasks"].update_one({"_id": task["_id"]}, {"$set": fields})


@db_retry
async def get_sources(job_id: ObjectId) -> List[Dict[str, Any]]:
    return await db["sources"].find({"job_id": job_id}, {"_id": 0, "job_id": 0, "user_id": 0}) \
        .sort("n", 1).to_list()


@db_retry
async def save_sources(job: Dict[str, Any], sources: List[Dict[str, Any]]) -> None:
    if sources:
        await db["sources"].bulk_write([
            UpdateOne(
                {"_id": f"{job['_id']}:{s['n']}"},
                {"$set": {**s, "job_id": job["_id"], "user_id": job["user_id"]}},
                upsert=True,
            )
            for s in sources
        ])


async def get_files(job: Dict[str, Any]) -> List[Dict[str, Any]]:
    ids = [ObjectId(i) for i in job.get("file_ids", [])]
    return await db["files"].find({"_id": {"$in": ids}, "user_id": job["user_id"]}).to_list()


async def earlier_report(job: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The report that this job checks again, in short."""
    old = job.get("previous_id") and await db["research_jobs"].find_one(
        {"_id": ObjectId(job["previous_id"]), "user_id": job["user_id"]}
    )
    if not old or not old.get("report"):
        return None
    keys = ("headline", "why", "executive_summary", "financial_analysis", "recommendation")
    return {"date": f"{old['created_at']:%Y-%m-%d}", **{k: old["report"].get(k, "") for k in keys}}


async def related_reports(job: Dict[str, Any], limit: int = 2) -> List[Dict[str, Any]]:
    """Memory: the user's own earlier reports on a similar question."""
    found = await db["research_jobs"].find(
        {
            "user_id": job["user_id"], "_id": {"$ne": job["_id"]},
            "status": COMPLETED, "$text": {"$search": job["query"]},
        },
        {"query": 1, "created_at": 1, "report.executive_summary": 1,
         "match": {"$meta": "textScore"}},
    ).sort([("match", {"$meta": "textScore"})]).limit(limit).to_list()
    return [
        {
            "job_id": str(r["_id"]), "query": r["query"], "date": f"{r['created_at']:%Y-%m-%d}",
            "summary": (r.get("report") or {}).get("executive_summary", "")[:1500],
        }
        for r in found if r["match"] >= 1
    ]


# --- used by the API ------------------------------------------------------

async def requeue(
    job: Dict[str, Any], fields: Dict[str, Any], event: str
) -> bool:
    """Put a job back in the queue, unless its state changed in the meantime."""
    at = now()
    result = await db["research_jobs"].update_one(
        {"_id": job["_id"], "status": job["status"]},
        {
            "$set": {**fields, "status": QUEUED, "stage": "queued", "runs": 0,
                     "queued_at": at, "updated_at": at},
            "$unset": {"error": "", "cancel_requested": "", "finished_at": ""},
            "$push": {"events": {"$each": [{"at": at, "message": event}], "$slice": -100}},
        },
    )
    return result.modified_count == 1


async def delete_jobs(ids: List[ObjectId]) -> None:
    # Children first: if this is interrupted, the job is still there to retry
    await db["agent_tasks"].delete_many({"job_id": {"$in": ids}})
    await db["sources"].delete_many({"job_id": {"$in": ids}})
    await db["research_jobs"].delete_many({"_id": {"$in": ids}})


async def delete_expired() -> int:
    if settings.REPORT_RETENTION_DAYS <= 0:
        return 0
    cutoff = now() - timedelta(days=settings.REPORT_RETENTION_DAYS)
    ids = [j["_id"] async for j in db["research_jobs"].find(
        {"status": {"$in": FINISHED + WAITING}, "updated_at": {"$lt": cutoff}}, {"_id": 1}
    )]
    if ids:
        await delete_jobs(ids)
    return len(ids)
