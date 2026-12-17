"""Resume extraction schema (Task 1).

Missing information stays ``None``/empty — the schema never invents contact
details, dates, employers, or qualifications (mission §8). Only ``full_name``
is required: a resume extraction without any name is not a resume.
"""

import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^[\+]?[(]?[0-9]{1,3}[)]?[-\s\.]?[(]?[0-9]{1,3}[)]?[-\s\.]?[0-9]{4,6}$")


class Education(BaseModel):
    model_config = ConfigDict(extra="forbid")

    institution: str = Field(..., min_length=1, description="Educational institution name")
    degree: str = Field(..., min_length=1, description="Degree or qualification")
    field_of_study: str | None = Field(default=None, description="Field of study/major")
    year: str | None = Field(default=None, description="Graduation year or period")
    grade: str | None = Field(default=None, description="Grade/GPA if applicable")


class Experience(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(..., min_length=1, description="Job title/position")
    company: str = Field(..., min_length=1, description="Company/organization name")
    location: str | None = Field(default=None, description="Work location")
    start: str = Field(..., min_length=1, description="Start date/period as written in CV")
    end: str | None = Field(default=None, description="End date/period, None if current")
    description: str = Field(default="", description="Role description and achievements")
    skills_used: list[str] = Field(default_factory=list, description="Skills used in this role")


class Project(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, description="Project name")
    description: str = Field(default="", description="Project description")
    technologies: list[str] = Field(default_factory=list, description="Technologies used")
    url: str | None = Field(default=None, description="Project URL if applicable")


class Certification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, description="Certification name")
    issuer: str = Field(..., min_length=1, description="Issuing organization")
    year: str | None = Field(default=None, description="Year obtained")
    expiry: str | None = Field(default=None, description="Expiry date if applicable")


class Language(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, description="Language name")
    proficiency: str = Field(default="", description="Proficiency level (e.g., Native, Fluent, Intermediate)")


class Resume(BaseModel):
    """Validated resume fields extracted from unstructured text."""

    model_config = ConfigDict(extra="forbid")

    # Personal information (nullable where a document may omit them)
    full_name: str = Field(..., min_length=1, description="Full name")
    email: str | None = Field(default=None, description="Email address if present in the document")
    phone: str | None = Field(default=None, description="Phone number")
    location: str | None = Field(default=None, description="Current location (city, country)")

    # Professional summary
    professional_summary: str | None = Field(default=None, description="Professional summary/objective")

    # Skills
    technical_skills: list[str] = Field(default_factory=list, description="Technical skills")
    soft_skills: list[str] = Field(default_factory=list, description="Soft skills")

    # Structured sections
    education: list[Education] = Field(default_factory=list, description="Education records")
    experience: list[Experience] = Field(default_factory=list, description="Work experience")
    projects: list[Project] = Field(default_factory=list, description="Projects")
    certifications: list[Certification] = Field(default_factory=list, description="Certifications")
    languages: list[Language] = Field(default_factory=list, description="Languages")

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str | None) -> str | None:
        if v is None:
            return None
        if not EMAIL_RE.match(v):
            raise ValueError(f"Invalid email address: {v!r}")
        return v.lower()

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v: str | None) -> str | None:
        if v is None or v.strip() == "":
            return None
        # Basic phone validation - allow various formats
        cleaned = re.sub(r"[\s\-\(\)\.]", "", v)
        if not re.match(r"^\+?\d{7,15}$", cleaned):
            raise ValueError(f"Invalid phone number format: {v!r}")
        return v
