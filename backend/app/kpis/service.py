"""Performance indicators from the three concept documents, for a period that ends today.

Period figures count events since the start date: new records, status changes from the change log and stage changes
from the application history. Pipeline figures describe the current state. Targets are the illustrative monthly
planning values from the concepts; they are guidance, not benchmarks.
"""

from collections import Counter, defaultdict
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from statistics import mean

from pydantic import Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.audit import AuditEntry
from app.core.schemas import Amount, Schema
from app.freelancers import scoring as freelancer_scoring
from app.freelancers.models import Freelancer, StaffingRequest
from app.freelancers.service import stale_availability
from app.recruiting.models import Application, ApplicationStage
from app.tenders.models import Tender, TenderAssessment

OPEN_PIPELINE = ("Qualified", "Bid/no-bid", "Submitted", "Negotiation")
CENT = Decimal("0.01")


class AcquisitionKpis(Schema):
    new_opportunities: int
    qualified: int
    bids_submitted: int
    won: int
    lost: int
    no_bid: int = Field(description="Tenders dropped before a bid was submitted")
    win_rate_percent: float | None
    open_pipeline_value_eur: Amount
    new_by_channel: dict[str, int]
    targets: dict[str, str]


class FreelancerKpis(Schema):
    new_requests: int
    open_requests: int
    proposals_per_open_request: float | None
    shortlist_days: float | None
    average_margin_percent: float | None
    availability_to_check: int
    targets: dict[str, str]


class RecruitingKpis(Schema):
    identified: int
    contacted: int
    responses: int
    response_rate_percent: float | None
    initial_interviews: int
    technical_interviews: int
    offers: int
    hires: int
    offer_acceptance_percent: float | None
    time_to_hire_days: float | None
    targets: dict[str, str]


class Kpis(Schema):
    since: date
    days: int
    acquisition: AcquisitionKpis
    freelancers: FreelancerKpis
    recruiting: RecruitingKpis


def _percent(part: int, whole: int) -> float | None:
    return round(part / whole * 100, 1) if whole else None


def _days(delta: timedelta) -> float:
    return delta.total_seconds() / 86400


def _naive(value: datetime) -> datetime:
    """SQLite returns timestamps without a zone; PostgreSQL returns them in UTC. Compare both as naive UTC."""
    return value.astimezone(UTC).replace(tzinfo=None) if value.tzinfo else value


def acquisition(db: Session, start: datetime) -> AcquisitionKpis:
    new = db.execute(select(Tender.channel, func.count()).where(Tender.created_at >= start).group_by(Tender.channel))
    by_channel = dict(new.all())
    changes = db.scalars(
        select(AuditEntry).where(AuditEntry.entity == "tender", AuditEntry.action == "assess", AuditEntry.at >= start)
    )
    reached: dict[str, set[str]] = defaultdict(set)
    for entry in changes:
        if "status" in entry.changes:
            reached[entry.changes["status"]].add(entry.entity_id)
    statuses = Counter(db.scalars(select(TenderAssessment.status)))
    pipeline = db.scalar(
        select(func.coalesce(func.sum(TenderAssessment.revenue_potential_eur), 0)).where(
            TenderAssessment.status.in_(OPEN_PIPELINE)
        )
    )
    return AcquisitionKpis(
        new_opportunities=sum(by_channel.values()),
        qualified=len(reached["Qualified"]),
        bids_submitted=len(reached["Submitted"]),
        won=len(reached["Won"]),
        lost=len(reached["Lost"]),
        no_bid=len(reached["No bid"]),
        win_rate_percent=_percent(statuses["Won"], statuses["Won"] + statuses["Lost"]),
        open_pipeline_value_eur=Decimal(pipeline or 0).quantize(CENT),
        new_by_channel=by_channel,
        targets={"newOpportunities": "40 per month", "qualified": "12 per month", "bidsSubmitted": "4 per month"},
    )


def freelancers(db: Session, start: datetime) -> FreelancerKpis:
    requests = list(db.scalars(select(StaffingRequest)))
    open_requests = [r for r in requests if r.status == "Open"]
    open_proposals = [p for r in open_requests for p in r.proposals]
    shortlist = [
        _days(_naive(min(p.created_at for p in r.proposals)) - _naive(r.created_at))
        for r in requests
        if r.proposals and _naive(r.created_at) >= _naive(start)
    ]
    margins = [m for p in open_proposals if (m := freelancer_scoring.commercials(p).margin_percent) is not None]
    return FreelancerKpis(
        new_requests=sum(1 for r in requests if _naive(r.created_at) >= _naive(start)),
        open_requests=len(open_requests),
        proposals_per_open_request=round(len(open_proposals) / len(open_requests), 1) if open_requests else None,
        shortlist_days=round(mean(shortlist), 1) if shortlist else None,
        average_margin_percent=round(mean(margins), 1) if margins else None,
        availability_to_check=db.scalar(
            select(func.count()).select_from(Freelancer).where(Freelancer.pool_status == "Active", stale_availability())
        )
        or 0,
        targets={
            "proposalsPerOpenRequest": "3 to 5 qualified profiles",
            "shortlistDays": "first shortlist within 2 to 5 working days",
            "availabilityToCheck": "review availability every 30 to 60 days",
        },
    )


def recruiting(db: Session, start: datetime) -> RecruitingKpis:
    events = db.execute(
        select(ApplicationStage.application_id, ApplicationStage.stage, ApplicationStage.at).where(
            ApplicationStage.at >= start
        )
    ).all()
    reached: dict[str, set[int]] = defaultdict(set)
    hired_at: dict[int, datetime] = {}
    for application_id, stage, at in events:
        reached[stage].add(application_id)
        if stage == "Contract":
            hired_at[application_id] = min(at, hired_at.get(application_id, at))
    created = dict(db.execute(select(Application.id, Application.created_at).where(Application.id.in_(hired_at))).all())
    durations = [_days(_naive(at) - _naive(created[a])) for a, at in hired_at.items() if a in created]
    contacted, responses = len(reached["Contacted"]), len(reached["Response"])
    offers, hires = len(reached["Offer"]), len(reached["Contract"])
    return RecruitingKpis(
        identified=len(reached["Identified"]),
        contacted=contacted,
        responses=responses,
        response_rate_percent=_percent(responses, contacted),
        initial_interviews=len(reached["Initial interview"]),
        technical_interviews=len(reached["Technical interview"]),
        offers=offers,
        hires=hires,
        offer_acceptance_percent=_percent(hires, offers),
        time_to_hire_days=round(mean(durations), 1) if durations else None,
        targets={
            "identified": "100 per recruiter and month",
            "contacted": "60",
            "responseRate": "30 %",
            "initialInterviews": "12",
            "technicalInterviews": "6",
            "offers": "2",
            "hires": "1",
            "timeToHire": "30 to 60 days",
            "offerAcceptance": "at least 75 %",
        },
    )


def kpis(db: Session, days: int) -> Kpis:
    since = clock.today() - timedelta(days=days)
    start = datetime.combine(since, datetime.min.time(), tzinfo=UTC)
    return Kpis(
        since=since,
        days=days,
        acquisition=acquisition(db, start),
        freelancers=freelancers(db, start),
        recruiting=recruiting(db, start),
    )
