"""What each agent must return. Gemini's replies are validated against these."""
from typing import Annotated, List, Literal, Optional

from pydantic import AfterValidator, BaseModel, Field, model_validator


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
    options: List[str] = []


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


class CostItem(BaseModel):
    name: Text
    annual_amount: float = Field(ge=0)


class Scenario(BaseModel):
    """Estimates only. Profit, margin and payback are calculated in code."""

    name: Text
    currency: str = "USD"
    upfront_investment: float = Field(ge=0)
    annual_revenue: float = Field(ge=0)
    annual_cost: float = Field(ge=0)
    # Optional detail, so that the user can change one number. When given,
    # revenue and cost are calculated from it.
    price_per_sale: Optional[float] = Field(None, ge=0)
    sales_per_year: Optional[float] = Field(None, ge=0)
    costs: List[CostItem] = []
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


class ClaimCheck(BaseModel):
    id: int
    supported_by: List[int] = []
    problem: str = ""


class FactCheck(BaseModel):
    checks: List[ClaimCheck]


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
    what_changed: List[str] = []
    assumptions: List[str] = []
    unresolved_questions: List[str] = []


class ComparisonRow(BaseModel):
    criterion: Text
    values: List[str] = Field(description="One short value per option, in the order of the options")
    best: str = Field("", description="The option that does best here, or empty if it is a tie")


class Comparison(BaseModel):
    options: List[Text] = Field(min_length=2, max_length=5)
    rows: List[ComparisonRow] = Field(min_length=2, max_length=8)
    winner: str = Field("", description="The best option overall, or empty if there is none")

    @model_validator(mode="after")
    def _complete(self):
        for row in self.rows:
            if len(row.values) != len(self.options):
                raise ValueError(f"'{row.criterion}' needs {len(self.options)} values, one per option")
            row.best = row.best if row.best in self.options else ""
        self.winner = self.winner if self.winner in self.options else ""
        return self


class ComparisonReport(ReportOutput):
    """Used when the question is a choice between named options."""

    comparison: Comparison


class ReportReview(BaseModel):
    approved: bool
    answers_question: bool = True
    issues: List[str] = []


class FollowUpAnswer(BaseModel):
    answer: Text
    source_ids: List[int] = []
    answered_from_report: bool = True
