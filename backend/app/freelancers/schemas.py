from datetime import date, datetime, timedelta
from typing import Annotated, Literal

from pydantic import Field, computed_field

from app.core import clock
from app.core.config import get_settings
from app.core.personal import PersonalDataFields
from app.core.schemas import (
    Amount,
    Email,
    LongText,
    Money,
    Name,
    Schema,
    ScoreOut,
    ShortText,
    Tags,
    Url,
    VersionCheck,
    partial,
)
from app.tenders.schemas import OpportunityId

Rating = Annotated[int, Field(strict=True, ge=1, le=5)]
ProfileType = Literal[
    "SAP functional", "SAP technical", "Transformation / cutover", "Data migration", "Project and process consulting"
]
WorkMode = Literal["Remote", "On-site", "Hybrid"]
ContractModel = Literal["Direct contract", "Via intermediary", "Subcontractor"]
PoolStatus = Literal["Active", "On hold", "Do not contact"]
RequestStatus = Literal["Open", "On hold", "Filled", "Cancelled"]
BillingModel = Literal["Daily rate", "Hourly rate", "Fixed price"]
ProposalStatus = Literal[
    "Identified", "Contacted", "Qualified", "Submitted", "Approved", "Contracted", "Completed", "Rejected", "On hold"
]


def availability_cutoff() -> date:
    return clock.today() - timedelta(days=get_settings().availability_check_days)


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


class FreelancerUpdate(partial(FreelancerFields, "FreelancerPatch"), VersionCheck):  # type: ignore[misc]
    retention_until: date = None  # type: ignore[assignment]


class FreelancerOut(FreelancerFields):
    id: int
    version: int
    retention_until: date
    created_at: datetime
    updated_at: datetime

    @computed_field(description="Availability never checked, or checked longer ago than APP_AVAILABILITY_CHECK_DAYS")
    @property
    def availability_stale(self) -> bool:
        checked = self.availability_checked_on
        return checked is None or checked < availability_cutoff()


class FreelancerRef(Schema):
    id: int
    name: str
    profile_type: str


class RequestFields(Schema):
    title: Name
    tender_id: OpportunityId | None = None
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


class RequestUpdate(partial(RequestFields, "RequestPatch"), VersionCheck):  # type: ignore[misc]
    pass


class RequestOut(RequestFields):
    id: int
    version: int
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


class ComplianceChecks(Schema):
    """Approval gates before a contractor starts. Each is true (cleared), false (failed) or null (open)."""

    status_review: bool | None = Field(None, description="Independent status, incl. status determination § 7a SGB IV")
    agency_work_review: bool | None = Field(None, description="No temporary agency work under the German AÜG")
    contract_review: bool | None = Field(None, description="Scope, fees, liability, IP, NDA, termination")
    client_approval: bool | None = Field(None, description="Client approved the subcontractor and the profile")
    privacy_review: bool | None = Field(None, description="Lawful basis to share the profile, GDPR obligations")
    evidence_review: bool | None = Field(None, description="Business and tax details, insurance, work permits")


class ProposalFields(Schema):
    scores: FreelancerScores = FreelancerScores()
    status: ProposalStatus = "Identified"
    mandatory_criteria_met: bool | None = None
    compliance: ComplianceChecks = ComplianceChecks()
    contractor_day_rate_eur: Money | None = None
    expenses_per_day_eur: Money | None = None
    intermediary_fee_per_day_eur: Money | None = None
    billing_model: BillingModel | None = None
    hours_per_day: Annotated[float, Field(gt=0, le=24)] | None = None
    payment_terms_days: Annotated[int, Field(ge=0, le=365)] | None = None
    owner: ShortText = ""
    next_action: LongText = ""
    notes: LongText = ""


class ProposalCreate(ProposalFields):
    freelancer_id: int


class ProposalUpdate(partial(ProposalFields, "ProposalPatch"), VersionCheck):  # type: ignore[misc]
    scores: FreelancerScores = None  # type: ignore[assignment]
    compliance: ComplianceChecks = None  # type: ignore[assignment]


class Commercials(Schema):
    client_day_rate_eur: Amount | None
    contractor_day_rate_eur: Amount | None
    expenses_per_day_eur: Amount | None
    intermediary_fee_per_day_eur: Amount | None
    contribution_per_day_eur: Amount | None = Field(
        description="Client rate minus contractor rate, expenses and intermediary fee, per day"
    )
    margin_percent: float | None = Field(description="Contribution as a share of the client rate, before overheads")


class ProposalOut(ProposalFields):
    id: int
    version: int
    freelancer: FreelancerRef
    request: RequestRef
    score: ScoreOut
    commercials: Commercials
    compliance_cleared: bool = Field(description="All six compliance checks are true")
    open_checks: list[str] = Field(description="Compliance checks that are not yet true")
    ready_for_approval: bool = Field(description="Mandatory criteria met and compliance cleared")
    created_at: datetime
    updated_at: datetime


class RequestDetail(RequestOut):
    proposals: list[ProposalOut]
