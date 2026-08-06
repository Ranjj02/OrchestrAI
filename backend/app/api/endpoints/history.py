from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from bson import ObjectId
from app.services.pdf_service import PDFService
import re

from app.database import research_collection

router = APIRouter()


@router.get(
    "/history/{history_id}/pdf",
    tags=["History"],
)
async def download_history_pdf(history_id: str):
    """
    Download a research report as a PDF.
    """

    try:
        document = research_collection.find_one(
            {"_id": ObjectId(history_id)}
        )

        if document is None:
            raise HTTPException(
                status_code=404,
                detail="History record not found.",
            )

        document["_id"] = str(document["_id"])

        pdf = PDFService.generate_report(document)

        

        filename = document.get("query", "report")

        filename = re.sub(r"[^\w\s-]", "", filename)

        filename = "_".join(filename.split())

        return Response(
    content=pdf,
    media_type="application/pdf",
    headers={
        "Content-Disposition": f'attachment; filename="{filename}.pdf"',
        "Access-Control-Expose-Headers": "Content-Disposition",
    },
)

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )

@router.get(
    "/history",
    tags=["History"],
)
async def get_history():
    """
    Return all saved research history.
    """

    try:
        documents = []

        cursor = (
            research_collection
            .find()
            .sort("timestamp", -1)
        )

        for doc in cursor:
            documents.append(
                {
                    "id": str(doc["_id"]),
                    "query": doc.get("query"),
                    "status": doc.get("status"),
                    "timestamp": doc.get("timestamp"),
                }
    )

        return documents

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )

@router.get(
    "/history/{history_id}",
    tags=["History"],
)
async def get_history_by_id(history_id: str):
    """
    Return a single research history record.
    """

    try:
        document = research_collection.find_one(
            {"_id": ObjectId(history_id)}
        )

        if document is None:
            raise HTTPException(
                status_code=404,
                detail="History record not found.",
            )

        document["_id"] = str(document["_id"])

        return document

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )

@router.delete(
    "/history/{history_id}",
    tags=["History"],
)
async def delete_history(history_id: str):
    """
    Delete a research history record.
    """

    try:
        result = research_collection.delete_one(
            {"_id": ObjectId(history_id)}
        )

        if result.deleted_count == 0:
            raise HTTPException(
                status_code=404,
                detail="History record not found.",
            )

        return {
            "message": "History record deleted successfully."
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )