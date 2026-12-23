from datetime import date
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.crud import create_entity, get_or_404, paginate, tag_filter, update_entity
from app.core.personal import with_retention
from app.freelancers.models import Freelancer, Proposal, StaffingRequest
from app.freelancers.schemas import (
    FreelancerOut,
    FreelancerRef,
    ProposalOut,
    RequestDetail,
    RequestOut,
    RequestRef,
    availability_cutoff,
)
from app.freelancers.scoring import commercials, evaluate, open_checks, ready_for_approval
from app.tenders.models import Tender

FREELANCER, REQUEST, PROPOSAL = "freelancer", "staffing_request", "proposal"


def _check_tender(db: Session, tender_id: str | None) -> None:
    if tender_id and db.get(Tender, tender_id) is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Unknown tender")


# Freelancers


def stale_availability() -> Any:
    """Filter for freelancers whose availability was never checked or not checked recently."""
    cutoff = availability_cutoff()
    return or_(Freelancer.availability_checked_on.is_(None), Freelancer.availability_checked_on < cutoff)


def list_freelancers(
    db: Session,
    *,
    limit: int,
    offset: int,
    q: str | None = None,
    profile_type: str | None = None,
    pool_status: str | None = None,
    sap_module: str | None = None,
    available_by: date | None = None,
    availability_stale: bool | None = None,
) -> tuple[list[FreelancerOut], int]:
    stmt = select(Freelancer)
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Freelancer.name.ilike(pattern),
                Freelancer.location.ilike(pattern),
                tag_filter(Freelancer.skills, q.strip()),
            )
        )
    if profile_type:
        stmt = stmt.where(Freelancer.profile_type == profile_type)
    if pool_status:
        stmt = stmt.where(Freelancer.pool_status == pool_status)
    if sap_module:
        stmt = stmt.where(tag_filter(Freelancer.sap_modules, sap_module))
    if available_by:
        stmt = stmt.where(or_(Freelancer.available_from.is_(None), Freelancer.available_from <= available_by))
    if availability_stale is not None:
        stmt = stmt.where(stale_availability() if availability_stale else ~stale_availability())
    items, total = paginate(db, stmt.order_by(Freelancer.name, Freelancer.id), limit, offset)
    return [FreelancerOut.model_validate(f) for f in items], total


def create_freelancer(db: Session, data: dict[str, Any], user_id: int) -> FreelancerOut:
    obj = create_entity(db, Freelancer, with_retention(data), user_id=user_id, entity=FREELANCER, personal=True)
    return FreelancerOut.model_validate(obj)


def update_freelancer(db: Session, freelancer_id: int, data: dict[str, Any], user_id: int) -> FreelancerOut:
    obj = get_or_404(db, Freelancer, freelancer_id, "Freelancer")
    return FreelancerOut.model_validate(update_entity(db, obj, data, user_id=user_id, entity=FREELANCER, personal=True))


# Staffing requests


def _request_out(req: StaffingRequest, proposal_count: int) -> RequestOut:
    fields = {f: getattr(req, f) for f in RequestOut.model_fields if f != "proposal_count"}
    return RequestOut(**fields, proposal_count=proposal_count)


def list_requests(
    db: Session, *, limit: int, offset: int, status_: str | None = None, tender_id: str | None = None
) -> tuple[list[RequestOut], int]:
    counts = select(Proposal.request_id, func.count().label("n")).group_by(Proposal.request_id).subquery()
    stmt = select(StaffingRequest, func.coalesce(counts.c.n, 0)).outerjoin(
        counts, counts.c.request_id == StaffingRequest.id
    )
    if status_:
        stmt = stmt.where(StaffingRequest.status == status_)
    if tender_id:
        stmt = stmt.where(StaffingRequest.tender_id == tender_id)
    stmt = stmt.order_by(StaffingRequest.start_date.is_(None), StaffingRequest.start_date, StaffingRequest.id)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.execute(stmt.limit(limit).offset(offset)).all()
    return [_request_out(req, n) for req, n in rows], total


def proposal_out(p: Proposal) -> ProposalOut:
    score = evaluate(p)
    return ProposalOut(
        **{
            f: getattr(p, f)
            for f in (
                "id",
                "version",
                "scores",
                "status",
                "mandatory_criteria_met",
                "compliance",
                "contractor_day_rate_eur",
                "expenses_per_day_eur",
                "intermediary_fee_per_day_eur",
                "billing_model",
                "hours_per_day",
                "payment_terms_days",
                "owner",
                "next_action",
                "notes",
                "created_at",
                "updated_at",
            )
        },
        freelancer=FreelancerRef.model_validate(p.freelancer),
        request=RequestRef.model_validate(p.request),
        score=score,
        commercials=commercials(p),
        compliance_cleared=not open_checks(p),
        open_checks=open_checks(p),
        ready_for_approval=ready_for_approval(p),
    )


def ranked(proposals: list[ProposalOut]) -> list[ProposalOut]:
    return sorted(proposals, key=lambda p: (-p.score.low, -p.score.high, p.id))


def get_request(db: Session, request_id: int) -> RequestDetail:
    req = get_or_404(db, StaffingRequest, request_id, "Staffing request")
    proposals = ranked([proposal_out(p) for p in req.proposals])
    base = _request_out(req, len(proposals))
    return RequestDetail(**base.model_dump(), proposals=proposals)


def create_request(db: Session, data: dict[str, Any], user_id: int) -> RequestDetail:
    _check_tender(db, data.get("tender_id"))
    obj = create_entity(db, StaffingRequest, data, user_id=user_id, entity=REQUEST)
    return get_request(db, obj.id)


def update_request(db: Session, request_id: int, data: dict[str, Any], user_id: int) -> RequestDetail:
    obj = get_or_404(db, StaffingRequest, request_id, "Staffing request")
    if data.get("tender_id"):
        _check_tender(db, data["tender_id"])
    update_entity(db, obj, data, user_id=user_id, entity=REQUEST)
    return get_request(db, request_id)


# Proposals


def create_proposal(db: Session, request_id: int, data: dict[str, Any], user_id: int) -> ProposalOut:
    get_or_404(db, StaffingRequest, request_id, "Staffing request")
    get_or_404(db, Freelancer, data["freelancer_id"], "Freelancer")
    exists = db.scalar(
        select(Proposal.id).where(Proposal.request_id == request_id, Proposal.freelancer_id == data["freelancer_id"])
    )
    if exists:
        raise HTTPException(status.HTTP_409_CONFLICT, "This freelancer is already proposed for this request")
    obj = create_entity(
        db, Proposal, {**data, "request_id": request_id}, user_id=user_id, entity=PROPOSAL, personal=True
    )
    return proposal_out(obj)


def update_proposal(db: Session, proposal_id: int, data: dict[str, Any], user_id: int) -> ProposalOut:
    obj = get_or_404(db, Proposal, proposal_id, "Proposal")
    return proposal_out(update_entity(db, obj, data, user_id=user_id, entity=PROPOSAL, personal=True))


def list_proposals_for_freelancer(db: Session, freelancer_id: int) -> list[ProposalOut]:
    get_or_404(db, Freelancer, freelancer_id, "Freelancer")
    rows = db.scalars(select(Proposal).where(Proposal.freelancer_id == freelancer_id).order_by(Proposal.id))
    return [proposal_out(p) for p in rows]
