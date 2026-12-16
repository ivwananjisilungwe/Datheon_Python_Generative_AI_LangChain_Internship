"""Resume extraction schema (Task 1).

Email is validated with a regex instead of pydantic EmailStr so the
foundation has no extra dependency (email-validator).
"""

import re

from pydantic import BaseModel, Field, field_validator

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class Experience(BaseModel):
    title: str = Field(..., min_length=1)
    company: str = Field(..., min_length=1)
    start: str = Field(..., min_length=1, description="Start date/period as written in CV")
    end: str | None = Field(default=None, description="End date/period, None if current")
    description: str = Field(default="")


class Education(BaseModel):
    institution: str = Field(..., min_length=1)
    degree: str = Field(..., min_length=1)
    year: str = Field(default="")


class Resume(BaseModel):
    """Validated resume fields extracted from unstructured text."""

    name: str = Field(..., min_length=1)
    email: str
    phone: str | None = None
    skills: list[str] = Field(default_factory=list)
    experience: list[Experience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        if not EMAIL_RE.match(v):
            raise ValueError(f"Invalid email address: {v!r}")
        return v
