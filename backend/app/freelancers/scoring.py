"""Freelancer assessment: six weighted criteria rated 1 to 5. Profiles from 80 points are prioritised."""

from decimal import ROUND_HALF_UP, Decimal

from app.core.schemas import ScoreOut
from app.core.scoring import Criterion, Scorecard
from app.freelancers.models import Proposal
from app.freelancers.schemas import Commercials, ComplianceChecks

SCORECARD = Scorecard(
    criteria=(
        Criterion("technical_expertise", "Technical expertise", 30),
        Criterion("project_references", "Project references", 25),
        Criterion("availability", "Availability / capacity", 15),
        Criterion("commercial_fit", "Daily rate / commercial fit", 15),
        Criterion("communication", "Communication / language", 10),
        Criterion("certifications", "Certifications / methods", 5),
    ),
    minimum=1,
    maximum=5,
)
PRIORITY = 80


def evaluate(proposal: Proposal) -> ScoreOut:
    points = SCORECARD.points(proposal.scores or {})
    if proposal.mandatory_criteria_met is False:
        label, reason = "Not suitable", "Mandatory criteria not met"
    elif points.low >= PRIORITY:
        label, reason = "Priority", f"At least {points.low:g} points"
    elif not points.complete and points.high >= PRIORITY:
        label, reason = "Needs input", f"{len(points.open_criteria)} of {len(SCORECARD.criteria)} criteria open"
    else:
        label, reason = "Standard", f"{points.text()} points, below {PRIORITY}"
    return ScoreOut(
        low=points.low, high=points.high, open_criteria=list(points.open_criteria), label=label, reason=reason
    )


COMPLIANCE_CHECKS = tuple(ComplianceChecks.model_fields)


def open_checks(proposal: Proposal) -> list[str]:
    done = proposal.compliance or {}
    return [c for c in COMPLIANCE_CHECKS if done.get(c) is not True]


def ready_for_approval(proposal: Proposal) -> bool:
    return proposal.mandatory_criteria_met is True and not open_checks(proposal)


def commercials(proposal: Proposal) -> Commercials:
    client = proposal.request.client_day_rate_eur
    contractor = proposal.contractor_day_rate_eur
    expenses = proposal.expenses_per_day_eur
    fee = proposal.intermediary_fee_per_day_eur
    contribution = margin = None
    if client and contractor is not None:
        contribution = client - contractor - (expenses or 0) - (fee or 0)
        margin = float((contribution * 100 / client).quantize(Decimal("0.1"), ROUND_HALF_UP))
    return Commercials(
        client_day_rate_eur=client,
        contractor_day_rate_eur=contractor,
        expenses_per_day_eur=expenses,
        intermediary_fee_per_day_eur=fee,
        contribution_per_day_eur=contribution,
        margin_percent=margin,
    )
