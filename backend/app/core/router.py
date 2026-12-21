"""Cross-area endpoints: overview figures, scorecards and the change log."""

from collections import Counter
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.auth.models import User
from app.core import clock
from app.core.audit import AuditEntry
from app.core.deps import DB, CurrentUser, PageParams
from app.core.schemas import Page, Schema
from app.core.scoring import Scorecard
from app.freelancers import scoring as freelancer_scoring
from app.freelancers.models import Freelancer, Proposal, StaffingRequest
from app.freelancers.service import stale_availability
from app.recruiting import scoring as recruiting_scoring
from app.recruiting.models import Application, Candidate, Job
from app.recruiting.schemas import ACTIVE_STAGES
from app.tenders import scoring as tender_scoring
from app.tenders.models import Tender

router = APIRouter(tags=["Overview"])


@router.get("/overview")
def overview(db: DB, _user: CurrentUser) -> dict[str, dict[str, Any]]:
    """Key figures for dashboards."""
    today = clock.today()
    now = clock.now()
    tenders = list(db.scalars(select(Tender)))
    open_tenders = [t for t in tenders if t.deadline_at is None or t.deadline_at >= now]
    proposals = list(db.scalars(select(Proposal).join(StaffingRequest).where(StaffingRequest.status == "Open")))
    decisions = Counter(tender_scoring.evaluate(t, t.assessment, now).label for t in open_tenders)
    return {
        "tenders": {
            "total": len(tenders),
            "open": len(open_tenders),
            "decisions": dict(decisions),
            "favourites": sum(1 for t in tenders if t.assessment and t.assessment.favourite),
        },
        "freelancers": {
            "pool": db.scalar(select(func.count()).where(Freelancer.pool_status == "Active")) or 0,
            "deletionOverdue": db.scalar(select(func.count()).where(Freelancer.retention_until < today)) or 0,
            "openRequests": db.scalar(select(func.count()).where(StaffingRequest.status == "Open")) or 0,
            "priorityProposals": sum(1 for p in proposals if freelancer_scoring.evaluate(p).label == "Priority"),
            "readyForApproval": sum(1 for p in proposals if freelancer_scoring.ready_for_approval(p)),
            "availabilityStale": db.scalar(
                select(func.count()).where(Freelancer.pool_status == "Active", stale_availability())
            )
            or 0,
        },
        "recruiting": {
            "openJobs": db.scalar(select(func.count()).where(Job.status == "Open")) or 0,
            "activeApplications": db.scalar(select(func.count()).where(Application.stage.in_(ACTIVE_STAGES))) or 0,
            "talentPool": db.scalar(select(func.count()).where(Candidate.talent_pool.is_(True))) or 0,
            "deletionOverdue": db.scalar(select(func.count()).where(Candidate.retention_until < today)) or 0,
        },
    }


def _describe(card: Scorecard, thresholds: dict[str, int]) -> dict[str, Any]:
    return {
        "criteria": [{"key": c.key, "label": c.label, "weight": c.weight} for c in card.criteria],
        "minimum": card.minimum,
        "maximum": card.maximum,
        "thresholds": thresholds,
    }


@router.get("/scorecards")
def scorecards(_user: CurrentUser) -> dict[str, dict[str, Any]]:
    """Criteria, weights and thresholds of each area, for building rating forms."""
    return {
        "tenders": _describe(
            tender_scoring.SCORECARD, {"bid": tender_scoring.BID, "escalate": tender_scoring.ESCALATE}
        ),
        "freelancers": _describe(freelancer_scoring.SCORECARD, {"priority": freelancer_scoring.PRIORITY}),
        "recruiting": _describe(recruiting_scoring.SCORECARD, {}),
    }


class AuditOut(Schema):
    id: int
    at: datetime
    username: str | None
    entity: str
    entity_id: str
    action: str
    changes: dict[str, Any]


@router.get("/audit")
def audit_log(
    db: DB,
    _user: CurrentUser,
    paging: PageParams,
    entity: Annotated[str | None, Query(max_length=40)] = None,
    entity_id: Annotated[str | None, Query(alias="entityId", max_length=64)] = None,
) -> Page[AuditOut]:
    """Who changed what and when, newest first."""
    stmt = select(AuditEntry, User.username).outerjoin(User, User.id == AuditEntry.user_id)
    if entity:
        stmt = stmt.where(AuditEntry.entity == entity)
    if entity_id:
        stmt = stmt.where(AuditEntry.entity_id == entity_id)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.execute(
        stmt.order_by(AuditEntry.at.desc(), AuditEntry.id.desc()).limit(paging.limit).offset(paging.offset)
    )
    items = [
        AuditOut(
            id=e.id, at=e.at, username=name, entity=e.entity, entity_id=e.entity_id, action=e.action, changes=e.changes
        )
        for e, name in rows
    ]
    return Page[AuditOut](items=items, total=total, limit=paging.limit, offset=paging.offset)
