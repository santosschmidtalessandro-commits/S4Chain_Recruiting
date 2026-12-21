from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import Field

from app.core.personal import PersonalDataFields
from app.core.schemas import Email, LongText, Name, Schema, ShortText, Tags, Url, partial
from app.freelancers.schemas import WorkMode

RoleLevel = Literal[
    "Junior Consultant",
    "Consultant",
    "Senior Consultant",
    "Manager / Director",
    "Solution Architect / Developer",
    "Data Migration Expert",
    "Cutover Manager",
    "Process Consultant",
]
Seniority = Literal["Junior", "Professional", "Senior", "Lead"]
Interest = Literal["Unknown", "Low", "Medium", "High"]
JobStatus = Literal["Open", "On hold", "Filled", "Closed"]


class JobFields(Schema):
    title: Name
    role_level: RoleLevel
    focus_areas: Tags = []
    location: ShortText = ""
    work_mode: WorkMode | None = None
    headcount: Annotated[int, Field(ge=1, le=100)] = 1
    description: LongText = ""
    mandatory_requirements: LongText = ""
    status: JobStatus = "Open"
    owner: ShortText = ""
    next_action: LongText = ""


JobUpdate = partial(JobFields, "JobPatch")


class JobOut(JobFields):
    id: int
    created_at: datetime
    updated_at: datetime


class CandidateFields(PersonalDataFields):
    name: Name
    email: Email | None = None
    phone: ShortText | None = None
    profile_url: Url | None = None
    source: ShortText = ""
    location: ShortText = ""
    role_interest: RoleLevel | None = None
    seniority: Seniority | None = None
    years_experience: Annotated[int, Field(ge=0, le=60)] | None = None
    expertise: Tags = []
    languages: Tags = []
    qualifications: LongText = ""
    salary_expectation_eur: (
        Annotated[int, Field(ge=0, le=1_000_000, description="Only if disclosed voluntarily")] | None
    ) = None
    availability: ShortText = ""
    interest: Interest = "Unknown"
    talent_pool: bool = False
    owner: ShortText = ""
    last_contact_on: date | None = None
    next_action: LongText = ""
    notes: LongText = ""


class CandidateUpdate(partial(CandidateFields, "CandidatePatch")):  # type: ignore[misc]
    retention_until: date = None  # type: ignore[assignment]


class CandidateOut(CandidateFields):
    id: int
    retention_until: date
    created_at: datetime
    updated_at: datetime
