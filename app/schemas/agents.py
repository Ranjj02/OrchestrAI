"""What each agent must return. Gemini's replies are validated against these."""
from typing import Annotated, List, Literal

from pydantic import AfterValidator, BaseModel, Field


def _not_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("must not be empty")
    return value.strip()


Text = Annotated[str, AfterValidator(_not_blank)]
AgentType = Literal["research", "competitor", "risk", "financial"]
Level = Literal["low", "medium", "high"]


class Assessment(BaseModel):
    verdict: Literal["ready", "proceed_with_assumptions", "needs_clarification"]
    questions: List[str] = []
    assumptions: List[str] = []
    industry: str = "Other"


class TaskSpec(BaseModel):
    id: str = ""
    agent_type: AgentType
    title: Text
    description: Text
    priority: Level = "medium"
    depends_on: List[str] = []


class Plan(BaseModel):
    summary: Text
    tasks: List[TaskSpec] = Field(min_length=1)


class PlanReview(BaseModel):
    approved: bool
    missing: List[str] = []
    duplicates: List[str] = []
    irrelevant: List[str] = []

    @property
    def problems(self) -> List[str]:
        return (
            [f"Missing: {x}" for x in self.missing]
            + [f"Duplicate: {x}" for x in self.duplicates]
            + [f"Not relevant: {x}" for x in self.irrelevant]
        )


class Finding(BaseModel):
    claim: Text
    source_ids: List[int] = []


class SourceDate(BaseModel):
    source_id: int
    published: str = Field(description="YYYY, YYYY-MM or YYYY-MM-DD")


class SpecialistOutput(BaseModel):
    summary: Text
    findings: List[Finding] = Field(min_length=1)
    source_dates: List[SourceDate] = []
    # The agent's own judgement of its work; drives the search loop
    enough_evidence: bool = True
    next_search: str = ""


class SearchQueries(BaseModel):
    queries: List[Text] = Field(min_length=1)


class ResearchOutput(SpecialistOutput):
    market_overview: str = ""
    key_trends: List[str] = []
    opportunities: List[str] = []


class Competitor(BaseModel):
    name: Text
    market_position: str = ""
    strengths: List[str] = []
    weaknesses: List[str] = []


class CompetitorOutput(SpecialistOutput):
    competitors: List[Competitor] = []


class Risk(BaseModel):
    category: str = "General"
    description: Text
    impact: Level = "medium"
    likelihood: Level = "medium"
    mitigation: str = ""


class RiskOutput(SpecialistOutput):
    risks: List[Risk] = []


class Scenario(BaseModel):
    """Estimates only. Profit, margin and payback are calculated in code."""

    name: Text
    currency: str = "USD"
    upfront_investment: float = Field(ge=0)
    annual_revenue: float = Field(ge=0)
    annual_cost: float = Field(ge=0)
    basis: str = ""


class FinancialOutput(SpecialistOutput):
    cost_drivers: List[str] = []
    scenarios: List[Scenario] = []


class Contradiction(BaseModel):
    description: Text
    resolved: bool = False


class GapAnalysis(BaseModel):
    sufficient: bool
    gaps: List[str] = []
    contradictions: List[Contradiction] = []
    new_tasks: List[TaskSpec] = []


class ReportOutput(BaseModel):
    executive_summary: Text
    market_analysis: str = ""
    competitor_landscape: str = ""
    financial_analysis: str = ""
    risk_analysis: str = ""
    recommendation: Text
    # The short answer at the top of the page, written last
    headline: str = ""
    why: str = ""
    reason_for: str = ""
    reason_against: str = ""
    next_step: str = ""
    assumptions: List[str] = []
    unresolved_questions: List[str] = []


class ReportReview(BaseModel):
    approved: bool
    answers_question: bool = True
    issues: List[str] = []


class FollowUpAnswer(BaseModel):
    answer: Text
    source_ids: List[int] = []
    answered_from_report: bool = True
