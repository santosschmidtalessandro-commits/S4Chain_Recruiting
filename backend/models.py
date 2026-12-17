"""Request and response models, including validation."""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Points = Annotated[int, Field(strict=True, ge=0, le=5)]
Text = Annotated[str, Field(max_length=2000)]
Stage = Literal["Identified", "Qualified", "Bid/no-bid", "Submitted", "Negotiation", "Won", "Lost"]


class Scores(BaseModel):
    """None means "Not set". A criterion that is not sent stays as it is."""
    model_config = ConfigDict(extra="forbid")
    technical_fit: Points | None = None
    references: Points | None = None
    capacity: Points | None = None
    commercial: Points | None = None
    strategic: Points | None = None


class ReviewUpdate(BaseModel):
    """Only the fields that are sent are changed."""
    model_config = ConfigDict(extra="forbid")
    scores: Scores = Scores()
    blocker: Text = ""
    status: Stage = "Identified"
    owner: Text = ""
    nextAction: Text = ""


class Version(BaseModel):
    id: str
    published: str
    deadline: str


class Tender(BaseModel):
    id: str
    shortName: str
    kind: str
    title: str
    buyer: str
    description: str
    published: str
    deadline: str  # German local time, or "" when there is none yet
    deadlineMovedFrom: str
    valueEur: float | None
    smeSuitable: bool | None
    platform: str
    note: str
    url: str = Field(pattern=r"^https?://")  # the page shows this as a link
    fit: int = Field(ge=0, le=5)
    fitReasons: list[str]
    versions: list[Version]
