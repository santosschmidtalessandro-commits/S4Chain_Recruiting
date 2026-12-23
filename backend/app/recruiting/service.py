from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.crud import create_entity, get_or_404, paginate, tag_filter, update_entity
from app.core.personal import with_retention
from app.recruiting.models import Application, ApplicationStage, Candidate, Job
from app.recruiting.schemas import ApplicationOut, CandidateOut, CandidateRef, JobDetail, JobOut, JobRef
from app.recruiting.scoring import evaluate

JOB, CANDIDATE, APPLICATION = "job", "candidate", "application"


def _job_out(job: Job, application_count: int) -> JobOut:
    fields = {f: getattr(job, f) for f in JobOut.model_fields if f != "application_count"}
    return JobOut(**fields, application_count=application_count)


def application_out(a: Application) -> ApplicationOut:
    return ApplicationOut(
        **{
            f: getattr(a, f)
            for f in (
                "id",
                "version",
                "scores",
                "stage",
                "mandatory_requirements_met",
                "owner",
                "next_action",
                "notes",
                "created_at",
                "updated_at",
            )
        },
        candidate=CandidateRef.model_validate(a.candidate),
        job=JobRef.model_validate(a.job),
        score=evaluate(a),
    )


def ranked(items: list[ApplicationOut]) -> list[ApplicationOut]:
    return sorted(items, key=lambda a: (-a.score.low, -a.score.high, a.id))


# Jobs


def list_jobs(db: Session, *, limit: int, offset: int, status_: str | None = None) -> tuple[list[JobOut], int]:
    counts = select(Application.job_id, func.count().label("n")).group_by(Application.job_id).subquery()
    stmt = select(Job, func.coalesce(counts.c.n, 0)).outerjoin(counts, counts.c.job_id == Job.id)
    if status_:
        stmt = stmt.where(Job.status == status_)
    stmt = stmt.order_by(Job.created_at.desc(), Job.id.desc())
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.execute(stmt.limit(limit).offset(offset)).all()
    return [_job_out(job, n) for job, n in rows], total


def get_job(db: Session, job_id: int) -> JobDetail:
    job = get_or_404(db, Job, job_id, "Job")
    applications = ranked([application_out(a) for a in job.applications])
    return JobDetail(**_job_out(job, len(applications)).model_dump(), applications=applications)


def create_job(db: Session, data: dict[str, Any], user_id: int) -> JobDetail:
    return get_job(db, create_entity(db, Job, data, user_id=user_id, entity=JOB).id)


def update_job(db: Session, job_id: int, data: dict[str, Any], user_id: int) -> JobDetail:
    update_entity(db, get_or_404(db, Job, job_id, "Job"), data, user_id=user_id, entity=JOB)
    return get_job(db, job_id)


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


# Applications


def create_application(db: Session, job_id: int, data: dict[str, Any], user_id: int) -> ApplicationOut:
    get_or_404(db, Job, job_id, "Job")
    get_or_404(db, Candidate, data["candidate_id"], "Candidate")
    exists = db.scalar(
        select(Application.id).where(Application.job_id == job_id, Application.candidate_id == data["candidate_id"])
    )
    if exists:
        raise HTTPException(status.HTTP_409_CONFLICT, "This candidate is already in the pipeline for this job")
    obj = create_entity(db, Application, {**data, "job_id": job_id}, user_id=user_id, entity=APPLICATION, personal=True)
    _record_stage(db, obj)
    return application_out(obj)


def update_application(db: Session, application_id: int, data: dict[str, Any], user_id: int) -> ApplicationOut:
    obj = get_or_404(db, Application, application_id, "Application")
    before = obj.stage
    update_entity(db, obj, data, user_id=user_id, entity=APPLICATION, personal=True)
    if obj.stage != before:
        _record_stage(db, obj)
    return application_out(obj)


def _record_stage(db: Session, application: Application) -> None:
    """Keeps the date of each stage change for funnel and time-to-hire figures."""
    db.add(ApplicationStage(application_id=application.id, stage=application.stage))
    db.commit()


def list_applications_for_candidate(db: Session, candidate_id: int) -> list[ApplicationOut]:
    get_or_404(db, Candidate, candidate_id, "Candidate")
    rows = db.scalars(select(Application).where(Application.candidate_id == candidate_id).order_by(Application.id))
    return [application_out(a) for a in rows]
