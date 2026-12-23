from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import Field

from app.core.personal import PersonalDataFields
from app.core.schemas import Email, LongText, Name, Schema, ScoreOut, ShortText, Tags, Url, VersionCheck, partial
from app.freelancers.schemas import WorkMode

Rating = Annotated[int, Field(strict=True, ge=1, le=5)]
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
Stage = Literal[
    "Identified",
    "Prequalified",
    "Contacted",
    "Response",
    "Initial interview",
    "Technical interview",
    "Management interview",
    "Offer",
    "Contract",
    "Onboarding",
    "Rejected",
    "No interest",
    "Follow-up",
    "Talent pool",
]
ACTIVE_STAGES = (
    "Identified",
    "Prequalified",
    "Contacted",
    "Response",
    "Initial interview",
    "Technical interview",
    "Management interview",
    "Offer",
    "Contract",
    "Follow-up",
)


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


class JobUpdate(partial(JobFields, "JobPatch"), VersionCheck):  # type: ignore[misc]
    pass


class JobOut(JobFields):
    id: int
    version: int
    application_count: int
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


class CandidateUpdate(partial(CandidateFields, "CandidatePatch"), VersionCheck):  # type: ignore[misc]
    retention_until: date = None  # type: ignore[assignment]


class CandidateOut(CandidateFields):
    id: int
    version: int
    retention_until: date
    created_at: datetime
    updated_at: datetime


class CandidateScores(Schema):
    sap_it_expertise: Rating | None = None
    project_experience: Rating | None = None
    methodology: Rating | None = None
    communication: Rating | None = None
    teamwork: Rating | None = None
    languages: Rating | None = None
    motivation: Rating | None = None
    certifications: Rating | None = None


class ApplicationFields(Schema):
    scores: CandidateScores = CandidateScores()
    stage: Stage = "Identified"
    mandatory_requirements_met: bool | None = None
    owner: ShortText = ""
    next_action: LongText = ""
    notes: LongText = ""


class ApplicationCreate(ApplicationFields):
    candidate_id: int


class ApplicationUpdate(partial(ApplicationFields, "ApplicationPatch"), VersionCheck):  # type: ignore[misc]
    scores: CandidateScores = None  # type: ignore[assignment]


class CandidateRef(Schema):
    id: int
    name: str
    seniority: str | None


class JobRef(Schema):
    id: int
    title: str


class ApplicationOut(ApplicationFields):
    id: int
    version: int
    candidate: CandidateRef
    job: JobRef
    score: ScoreOut
    created_at: datetime
    updated_at: datetime


class JobDetail(JobOut):
    applications: list[ApplicationOut]
