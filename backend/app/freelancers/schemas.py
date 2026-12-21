from datetime import date, datetime
from typing import Literal

from app.core.personal import PersonalDataFields
from app.core.schemas import Email, LongText, Money, Name, ShortText, Tags, Url, partial

ProfileType = Literal[
    "SAP functional", "SAP technical", "Transformation / cutover", "Data migration", "Project and process consulting"
]
WorkMode = Literal["Remote", "On-site", "Hybrid"]
ContractModel = Literal["Direct contract", "Via intermediary", "Subcontractor"]
PoolStatus = Literal["Active", "On hold", "Do not contact"]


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
