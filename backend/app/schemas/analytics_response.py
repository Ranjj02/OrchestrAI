from pydantic import BaseModel
from typing import List, Dict


class TrendPoint(BaseModel):
    date: str
    count: int


class IndustryPoint(BaseModel):
    name: str
    count: int


class AnalyticsResponse(BaseModel):
    total_reports: int
    completed_reports: int
    failed_reports: int
    success_rate: float
    average_confidence: float

    reports_over_time: List[TrendPoint]

    industry_distribution: List[IndustryPoint]

    agent_execution: Dict[str, int]