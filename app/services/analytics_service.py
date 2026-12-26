from typing import Any, Dict

from app.database import db
from app.jobs import store


async def get_analytics(user_id: str) -> Dict[str, Any]:
    done = {"$in": ["$status", [store.COMPLETED, store.PARTIAL]]}
    cursor = await db["research_jobs"].aggregate([
        {"$match": {"user_id": user_id}},
        {"$facet": {
            "status": [{"$group": {"_id": "$status", "count": {"$sum": 1}}}],
            "totals": [{"$group": {
                "_id": None,
                "duration": {"$avg": {"$cond": [done, "$duration_ms", None]}},
                "evidence": {"$avg": {"$cond": [done, "$evidence.score", None]}},
                "tokens": {"$sum": "$usage.total_tokens"},
                "calls": {"$sum": "$usage.calls"},
            }}],
            "days": [
                {"$group": {
                    "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
                    "count": {"$sum": 1},
                }},
                {"$sort": {"_id": -1}}, {"$limit": 30}, {"$sort": {"_id": 1}},
            ],
            "industries": [
                {"$group": {"_id": {"$ifNull": ["$industry", "Other"]}, "count": {"$sum": 1}}},
                {"$sort": {"count": -1, "_id": 1}}, {"$limit": 6},
            ],
        }},
    ])
    jobs = (await cursor.to_list())[0]
    cursor = await db["agent_tasks"].aggregate([
        {"$match": {"user_id": user_id, "status": {"$in": ["completed", "failed"]}}},
        {"$group": {
            "_id": "$agent",
            "runs": {"$sum": 1},
            "failed": {"$sum": {"$cond": [{"$eq": ["$status", "failed"]}, 1, 0]}},
            "average_ms": {"$avg": "$duration_ms"},
        }},
        {"$sort": {"_id": 1}},
    ])
    agents = await cursor.to_list()

    by_status = {row["_id"]: row["count"] for row in jobs["status"]}
    totals = jobs["totals"][0] if jobs["totals"] else {}
    reports = by_status.get(store.COMPLETED, 0) + by_status.get(store.PARTIAL, 0)
    ended = reports + by_status.get(store.FAILED, 0)

    return {
        "total": sum(by_status.values()),
        "by_status": by_status,
        "success_rate": round(reports / ended * 100) if ended else None,
        "average_duration_ms": totals.get("duration"),
        "average_evidence_score": totals.get("evidence"),
        "total_tokens": totals.get("tokens") or 0,
        "total_calls": totals.get("calls") or 0,
        "failed_tasks": sum(a["failed"] for a in agents),
        "over_time": [{"date": d["_id"], "count": d["count"]} for d in jobs["days"]],
        "industries": [{"name": i["_id"], "count": i["count"]} for i in jobs["industries"]],
        "agents": [
            {"name": a["_id"], "runs": a["runs"], "failed": a["failed"],
             "average_ms": a["average_ms"]}
            for a in agents
        ],
    }
