from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import Field

from app.core.personal import PersonalDataFields
from app.core.schemas import Email, LongText, Money, Name, Schema, ScoreOut, ShortText, Tags, Url, partial
from app.tenders.schemas import NoticeId

Rating = Annotated[int, Field(strict=True, ge=1, le=5)]
ProfileType = Literal[
    "SAP functional", "SAP technical", "Transformation / cutover", "Data migration", "Project and process consulting"
]
WorkMode = Literal["Remote", "On-site", "Hybrid"]
ContractModel = Literal["Direct contract", "Via intermediary", "Subcontractor"]
PoolStatus = Literal["Active", "On hold", "Do not contact"]
RequestStatus = Literal["Open", "On hold", "Filled", "Cancelled"]
ProposalStatus = Literal[
    "Identified", "Contacted", "Qualified", "Submitted", "Approved", "Contracted", "Completed", "Rejected", "On hold"
]


class FreelancerFields(PersonalDataFields):
    name: Name
    email: Email | None = None
    phone: ShortText | None = None
    profile_url: Url | None = None
    source: ShortText = ""
    profile_type: ProfileType
    sap_modules: Tags = []
    skills: Tags = []
    languages: Tags = []
    certifications: Tags = []
    location: ShortText = ""
    work_mode: WorkMode | None = None
    day_rate_eur: Money | None = None
    contract_model: ContractModel | None = None
    available_from: date | None = None
    availability_checked_on: date | None = None
    project_references: LongText = ""
    pool_status: PoolStatus = "Active"
    owner: ShortText = ""
    next_action: LongText = ""
    notes: LongText = ""


class FreelancerUpdate(partial(FreelancerFields, "FreelancerPatch")):  # type: ignore[misc]
    retention_until: date = None  # type: ignore[assignment]


class FreelancerOut(FreelancerFields):
    id: int
    retention_until: date
    created_at: datetime
    updated_at: datetime


class FreelancerRef(Schema):
    id: int
    name: str
    profile_type: str


class RequestFields(Schema):
    title: Name
    tender_id: NoticeId | None = None
    profile_type: ProfileType
    sap_modules: Tags = []
    scope: LongText = ""
    mandatory_criteria: LongText = ""
    desirable_criteria: LongText = ""
    start_date: date | None = None
    duration_months: Annotated[int, Field(ge=1, le=120)] | None = None
    capacity_percent: Annotated[int, Field(ge=1, le=100)] | None = None
    location: ShortText = ""
    work_mode: WorkMode | None = None
    language: ShortText = ""
    client_day_rate_eur: Money | None = None
    max_day_rate_eur: Money | None = None
    status: RequestStatus = "Open"
    owner: ShortText = ""
    next_action: LongText = ""


RequestUpdate = partial(RequestFields, "RequestPatch")


class RequestOut(RequestFields):
    id: int
    proposal_count: int
    created_at: datetime
    updated_at: datetime


class RequestRef(Schema):
    id: int
    title: str


class FreelancerScores(Schema):
    technical_expertise: Rating | None = None
    project_references: Rating | None = None
    availability: Rating | None = None
    commercial_fit: Rating | None = None
    communication: Rating | None = None
    certifications: Rating | None = None


class ProposalFields(Schema):
    scores: FreelancerScores = FreelancerScores()
    status: ProposalStatus = "Identified"
    mandatory_criteria_met: bool | None = None
    compliance_cleared: bool | None = None
    contractor_day_rate_eur: Money | None = None
    expenses_per_day_eur: Money | None = None
    owner: ShortText = ""
    next_action: LongText = ""
    notes: LongText = ""


class ProposalCreate(ProposalFields):
    freelancer_id: int


class ProposalUpdate(partial(ProposalFields, "ProposalPatch")):  # type: ignore[misc]
    scores: FreelancerScores = None  # type: ignore[assignment]


class Commercials(Schema):
    client_day_rate_eur: float | None
    contractor_day_rate_eur: float | None
    expenses_per_day_eur: float | None
    contribution_per_day_eur: float | None = Field(description="Client rate minus contractor rate and expenses")
    margin_percent: float | None = Field(description="Contribution as a share of the client rate, before overheads")


class ProposalOut(ProposalFields):
    id: int
    freelancer: FreelancerRef
    request: RequestRef
    score: ScoreOut
    commercials: Commercials
    ready_for_approval: bool = Field(description="Mandatory criteria met and compliance cleared")
    created_at: datetime
    updated_at: datetime


class RequestDetail(RequestOut):
    proposals: list[ProposalOut]
