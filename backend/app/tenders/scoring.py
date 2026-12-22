"""Bid/no-bid rules: five weighted criteria rated 0 to 5, blockers and decision thresholds."""

from datetime import datetime

from app.core.schemas import ScoreOut
from app.core.scoring import Criterion, Scorecard
from app.tenders.models import Tender, TenderAssessment

SCORECARD = Scorecard(
    criteria=(
        Criterion("technical_fit", "Technical fit", 30),
        Criterion("references", "References and eligibility", 25),
        Criterion("capacity", "Resources and availability", 20),
        Criterion("commercial", "Commercial viability", 15),
        Criterion("strategic", "Strategic value", 10),
    ),
    minimum=0,
    maximum=5,
)
BID = 75
ESCALATE = 60


def ratings(tender: Tender, assessment: TenderAssessment | None) -> dict[str, int | None]:
    """The suggested technical fit of a TED notice applies until someone rates it. Manual entries have none."""
    suggested = {"technical_fit": tender.fit} if tender.channel == "TED" else {}
    return {**suggested, **(assessment.scores if assessment else {})}


def evaluate(tender: Tender, assessment: TenderAssessment | None, now: datetime) -> ScoreOut:
    given = ratings(tender, assessment)
    points = SCORECARD.points(given)
    blockers = []
    if assessment and assessment.blocker.strip():
        blockers.append(assessment.blocker.strip())
    if assessment and assessment.mandatory_criteria_met is False:
        blockers.append("Mandatory criteria not met")
    if tender.deadline_at and tender.deadline_at < now:
        blockers.append("Deadline has passed")
    if given.get("technical_fit") == 0:
        blockers.append("Technical fit is 0")

    if blockers:
        label, reason = "No bid", ". ".join(blockers)
    elif points.high < ESCALATE:
        label, reason = "No bid", f"Cannot reach {ESCALATE} points"
    elif points.low >= BID:
        label, reason = "Consider bid", f"At least {points.low:g} points"
    elif not points.complete:
        label, reason = "Needs input", f"{len(points.open_criteria)} of {len(SCORECARD.criteria)} criteria open"
    elif points.low >= ESCALATE:
        label, reason = "Escalate", f"{points.low:g} points, management decides"
    else:
        label, reason = "No bid", f"{points.low:g} points, below {ESCALATE}"
    return ScoreOut(
        low=points.low, high=points.high, open_criteria=list(points.open_criteria), label=label, reason=reason
    )
