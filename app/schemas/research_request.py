from pydantic import BaseModel, Field


class ResearchRequest(BaseModel):
    """
    Request payload for starting a business research workflow.
    """

    query: str = Field(
        ...,
        min_length=5,
        max_length=500,
        description="Business research question."
    )