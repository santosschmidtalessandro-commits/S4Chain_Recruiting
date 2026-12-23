from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import Field, StringConstraints, computed_field

from app.core.schemas import LongText, Money, Schema, ScoreOut, ShortText, Tags, Url, VersionCheck, partial

NoticeId = Annotated[str, StringConstraints(pattern=r"^\d{1,10}-\d{4}$")]
OPPORTUNITY_ID_PATTERN = r"^(\d{1,10}-\d{4}|OPP-\d{1,8})$"
OpportunityId = Annotated[str, StringConstraints(pattern=OPPORTUNITY_ID_PATTERN)]
Deadline = Annotated[str, StringConstraints(pattern=r"^(\d{4}-\d{2}-\d{2}(T\d{2}:\d{2})?)?$")]
Rating = Annotated[int, Field(strict=True, ge=0, le=5)]
TenderStatus = Literal["Identified", "Qualified", "Bid/no-bid", "Submitted", "Negotiation", "Won", "Lost", "No bid"]
NEXT_STATUSES: dict[str, tuple[str, ...]] = {
    "Identified": ("Qualified", "No bid"),
    "Qualified": ("Identified", "Bid/no-bid", "No bid"),
    "Bid/no-bid": ("Qualified", "Submitted", "No bid"),
    "Submitted": ("Negotiation", "Won", "Lost"),
    "Negotiation": ("Submitted", "Won", "Lost"),
    "Won": ("Negotiation",),
    "Lost": ("Negotiation",),
    "No bid": ("Identified",),
}
"""Status changes a tender may make: forward through the bid process, one step back to correct a mistake,
"No bid" until the bid is submitted, and a closed tender reopened only to the step before the result."""
NoticeKind = Literal["planning", "competition", "result", "change"]
ManualChannel = Literal["Other public portal", "Supplier portal", "Project board", "Partner network", "Direct contact"]
Channel = Literal["TED", "Other public portal", "Supplier portal", "Project board", "Partner network", "Direct contact"]


class Version(Schema):
    id: NoticeId
    published: str
    deadline: Deadline


class TenderIn(Schema):
    """A notice as delivered by the TED import."""

    id: NoticeId
    short_name: ShortText = ""
    kind: NoticeKind
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    buyer: ShortText = ""
    description: LongText = ""
    published: date | None = None
    deadline: Deadline = ""
    deadline_moved_from: Deadline = ""
    value_eur: Money | None = None
    sme_suitable: bool | None = None
    platform: ShortText = ""
    note: LongText = ""
    url: Url
    fit: Annotated[int, Field(ge=0, le=5)] = 0
    fit_reasons: Tags = []
    versions: Annotated[list[Version], Field(max_length=50)] = []


class TenderScores(Schema):
    technical_fit: Rating | None = None
    references: Rating | None = None
    capacity: Rating | None = None
    commercial: Rating | None = None
    strategic: Rating | None = None


class AssessmentFields(Schema):
    scores: TenderScores = TenderScores()
    status: TenderStatus = "Identified"
    blocker: LongText = ""
    mandatory_criteria_met: bool | None = None
    owner: ShortText = ""
    next_action: LongText = ""
    follow_up_on: date | None = None
    favourite: bool = False
    sap_modules: Tags = []
    lot: ShortText = ""
    contact: ShortText = ""
    eligibility: LongText = ""
    available_consultants: Annotated[int, Field(ge=0, le=1000)] | None = None
    revenue_potential_eur: Money | None = None
    margin_percent: Annotated[float, Field(ge=-100, le=100)] | None = None


class AssessmentUpdate(partial(AssessmentFields, "AssessmentPatch"), VersionCheck):  # type: ignore[misc]
    """Only the fields that are sent change. Ratings are merged one by one; null clears a rating."""

    scores: TenderScores = None  # type: ignore[assignment]


class AssessmentOut(AssessmentFields):
    version: int = Field(0, description="0 until the assessment is first saved")
    updated_at: datetime | None = None

    @computed_field(description="Statuses this tender may move to next")  # type: ignore[prop-decorator]
    @property
    def next_statuses(self) -> list[TenderStatus]:
        return list(NEXT_STATUSES[self.status])  # type: ignore[arg-type]


class OpportunityFields(Schema):
    """An opportunity from a source other than TED, entered by hand."""

    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    channel: ManualChannel
    platform: ShortText = Field("", description="Portal, board or partner, for example a supplier portal's name")
    buyer: ShortText = ""
    description: LongText = ""
    published: date | None = None
    deadline: Deadline = ""
    value_eur: Money | None = None
    url: Url | None = None
    note: LongText = ""


class OpportunityUpdate(partial(OpportunityFields, "OpportunityPatch"), VersionCheck):  # type: ignore[misc]
    pass


class TenderOut(TenderIn):
    id: OpportunityId
    version: int = Field(description="Version of the notice or opportunity itself; the assessment has its own")
    channel: Channel
    url: str
    assessment: AssessmentOut
    score: ScoreOut


class ImportResult(Schema):
    created: int
    updated: int
    replaced: int = Field(description="Older notice versions replaced by a newer one; their assessment was moved")
    ignored: int = Field(description="Notices skipped because a newer version is already stored")
