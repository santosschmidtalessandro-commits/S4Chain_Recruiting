from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.crud import create_entity, get_or_404, paginate, tag_filter, update_entity
from app.core.personal import with_retention
from app.recruiting.models import Candidate, Job
from app.recruiting.schemas import CandidateOut, JobOut

JOB, CANDIDATE = "job", "candidate"


# Jobs


def list_jobs(db: Session, *, limit: int, offset: int, status_: str | None = None) -> tuple[list[JobOut], int]:
    stmt = select(Job)
    if status_:
        stmt = stmt.where(Job.status == status_)
    items, total = paginate(db, stmt.order_by(Job.created_at.desc(), Job.id.desc()), limit, offset)
    return [JobOut.model_validate(j) for j in items], total


def create_job(db: Session, data: dict[str, Any], user_id: int) -> JobOut:
    return JobOut.model_validate(create_entity(db, Job, data, user_id=user_id, entity=JOB))


def update_job(db: Session, job_id: int, data: dict[str, Any], user_id: int) -> JobOut:
    obj = get_or_404(db, Job, job_id, "Job")
    return JobOut.model_validate(update_entity(db, obj, data, user_id=user_id, entity=JOB))


# Candidates


def list_candidates(
    db: Session,
    *,
    limit: int,
    offset: int,
    q: str | None = None,
    talent_pool: bool | None = None,
    role_interest: str | None = None,
    expertise: str | None = None,
) -> tuple[list[CandidateOut], int]:
    stmt = select(Candidate)
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Candidate.name.ilike(pattern),
                Candidate.location.ilike(pattern),
                tag_filter(Candidate.expertise, q.strip()),
            )
        )
    if talent_pool is not None:
        stmt = stmt.where(Candidate.talent_pool.is_(talent_pool))
    if role_interest:
        stmt = stmt.where(Candidate.role_interest == role_interest)
    if expertise:
        stmt = stmt.where(tag_filter(Candidate.expertise, expertise))
    items, total = paginate(db, stmt.order_by(Candidate.name, Candidate.id), limit, offset)
    return [CandidateOut.model_validate(c) for c in items], total


def create_candidate(db: Session, data: dict[str, Any], user_id: int) -> CandidateOut:
    obj = create_entity(db, Candidate, with_retention(data), user_id=user_id, entity=CANDIDATE, personal=True)
    return CandidateOut.model_validate(obj)


def update_candidate(db: Session, candidate_id: int, data: dict[str, Any], user_id: int) -> CandidateOut:
    obj = get_or_404(db, Candidate, candidate_id, "Candidate")
    return CandidateOut.model_validate(update_entity(db, obj, data, user_id=user_id, entity=CANDIDATE, personal=True))
