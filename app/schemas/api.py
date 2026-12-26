import re
from typing import Annotated, List

from pydantic import AfterValidator, BaseModel, Field, StringConstraints

from app.config import settings


def _email(value: str) -> str:
    value = value.strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
        raise ValueError("Enter a valid email address.")
    return value


Email = Annotated[str, Field(max_length=254), AfterValidator(_email)]
Password = Annotated[str, Field(min_length=10, max_length=128)]


def _trimmed(minimum: int, maximum: int):
    return Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=minimum, max_length=maximum),
    ]


class Credentials(BaseModel):
    email: Email
    password: Password


class PasswordChange(BaseModel):
    current_password: Annotated[str, Field(max_length=128)]
    new_password: Password


def _short(maximum: int):
    return Annotated[str, StringConstraints(strip_whitespace=True, max_length=maximum)]


class BusinessProfile(BaseModel):
    """Everything is optional. Used for questions about the user's own business."""

    name: _short(100) = ""
    industry: _short(100) = ""
    location: _short(100) = ""
    size: _short(100) = ""
    budget: _short(100) = ""
    goals: _short(500) = ""


class ResearchRequest(BaseModel):
    query: _trimmed(5, 500)
    review_plan: bool = False
    use_profile: bool = True
    file_ids: List[str] = Field([], max_length=settings.MAX_FILES_PER_JOB)


class ClarifyRequest(BaseModel):
    answer: _trimmed(2, 1000)


class PlanDecision(BaseModel):
    approved: bool
    feedback: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] = ""


class AskRequest(BaseModel):
    question: _trimmed(3, 500)
