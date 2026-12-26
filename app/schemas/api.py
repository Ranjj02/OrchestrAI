import re
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field, StringConstraints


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


class ResearchRequest(BaseModel):
    query: _trimmed(5, 500)
    review_plan: bool = False


class ClarifyRequest(BaseModel):
    answer: _trimmed(2, 1000)


class PlanDecision(BaseModel):
    approved: bool
    feedback: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] = ""


class AskRequest(BaseModel):
    question: _trimmed(3, 500)
