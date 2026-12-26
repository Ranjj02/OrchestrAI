from fastapi import APIRouter, HTTPException
from datetime import datetime
from app.config import settings

from app.database import research_collection
from app.orchestrator import Orchestrator
from app.schemas import ResearchRequest, ResearchResponse

router = APIRouter()

orchestrator = Orchestrator()

from bson import ObjectId

MOCK_REPORT_ID = "6a734f9a17e060f2ae20a73e"


def get_mock_report():
    """
    Return a fixed mock report for frontend development.
    """

    document = research_collection.find_one(
        {
            "_id": ObjectId(MOCK_REPORT_ID)
        }
    )

    if document:
        return document["result"]

    return None
@router.post(
    "/research",
    response_model=ResearchResponse,
    tags=["Research"],
)
async def research(request: ResearchRequest):
    """
    Execute the complete multi-agent research workflow.
    """

    try:
        print("=" * 60)
        print("Incoming Query:", request.query)
        print("=" * 60)
        #result = await orchestrator.execute(request.query)

        if settings.USE_MOCK_DATA:

            result = get_mock_report()

            if result is None:
                raise HTTPException(
                    status_code=404,
                    detail="No mock reports available."
                )
        else:

            result = await orchestrator.execute(request.query)

            # A failed planner or report is returned, not raised. Raise it so
            # the run is saved as "failed" with its reason.
            for step in (result, result.get("report", {})):
                if step.get("status") == "error":
                    raise RuntimeError(step["summary"])

        research_document = {
            "query": request.query,
            "status": "completed",
            "timestamp": datetime.utcnow(),
            "result": result,
        }

        insert_result = research_collection.insert_one(
            research_document
        )
        result["history_id"] = str(insert_result.inserted_id)
        return result
    except Exception as exc:

        print("=" * 60)
        print("REAL ERROR:", repr(exc))
        print("=" * 60)

        try:
            error_document = {
                "query": request.query,
                "status": "failed",
                "timestamp": datetime.utcnow(),
                "error": str(exc),
            }

            research_collection.insert_one(error_document)

        except Exception:
            # Ignore database logging failures.
            # We still want to return the original error.
            pass

        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )