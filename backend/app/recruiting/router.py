from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.crud import delete_entity, get_or_404
from app.core.deps import DB, CurrentUser, PageParams
from app.core.schemas import Page
from app.recruiting import service
from app.recruiting.models import Application, Candidate, Job
from app.recruiting.schemas import (
    ApplicationCreate,
    ApplicationOut,
    ApplicationUpdate,
    CandidateFields,
    CandidateOut,
    CandidateUpdate,
    JobDetail,
    JobFields,
    JobOut,
    JobStatus,
    JobUpdate,
    RoleLevel,
)

router = APIRouter(tags=["Recruiting"])


@router.get("/jobs")
def list_jobs(
    db: DB, _user: CurrentUser, paging: PageParams, status_: Annotated[JobStatus | None, Query(alias="status")] = None
) -> Page[JobOut]:
    items, total = service.list_jobs(db, limit=paging.limit, offset=paging.offset, status_=status_)
    return Page[JobOut](items=items, total=total, limit=paging.limit, offset=paging.offset)


@router.post("/jobs", status_code=status.HTTP_201_CREATED)
def create_job(db: DB, user: CurrentUser, body: JobFields) -> JobDetail:
    return service.create_job(db, body.model_dump(), user.id)


@router.get("/jobs/{job_id}")
def get_job(db: DB, _user: CurrentUser, job_id: int) -> JobDetail:
    """The job with its applications, best score first."""
    return service.get_job(db, job_id)


@router.patch("/jobs/{job_id}")
def update_job(db: DB, user: CurrentUser, job_id: int, body: JobUpdate) -> JobDetail:
    return service.update_job(db, job_id, body.model_dump(exclude_unset=True), user.id)


@router.delete("/jobs/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job(db: DB, user: CurrentUser, job_id: int) -> None:
    delete_entity(db, get_or_404(db, Job, job_id, "Job"), user_id=user.id, entity=service.JOB)


@router.post("/jobs/{job_id}/applications", status_code=status.HTTP_201_CREATED)
def create_application(db: DB, user: CurrentUser, job_id: int, body: ApplicationCreate) -> ApplicationOut:
    return service.create_application(db, job_id, body.model_dump(), user.id)


@router.get("/candidates")
def list_candidates(
    db: DB,
    _user: CurrentUser,
    paging: PageParams,
    q: Annotated[str | None, Query(max_length=200, description="Search in name, location and expertise")] = None,
    talent_pool: Annotated[bool | None, Query(alias="talentPool")] = None,
    role_interest: Annotated[RoleLevel | None, Query(alias="roleInterest")] = None,
    expertise: Annotated[str | None, Query(max_length=80)] = None,
) -> Page[CandidateOut]:
    items, total = service.list_candidates(
        db,
        limit=paging.limit,
        offset=paging.offset,
        q=q,
        talent_pool=talent_pool,
        role_interest=role_interest,
        expertise=expertise,
    )
    return Page[CandidateOut](items=items, total=total, limit=paging.limit, offset=paging.offset)


@router.post("/candidates", status_code=status.HTTP_201_CREATED)
def create_candidate(db: DB, user: CurrentUser, body: CandidateFields) -> CandidateOut:
    """Adds a candidate. The deletion date defaults to the configured retention period."""
    return service.create_candidate(db, body.model_dump(), user.id)


@router.get("/candidates/{candidate_id}")
def get_candidate(db: DB, _user: CurrentUser, candidate_id: int) -> CandidateOut:
    return CandidateOut.model_validate(get_or_404(db, Candidate, candidate_id, "Candidate"))


@router.patch("/candidates/{candidate_id}")
def update_candidate(db: DB, user: CurrentUser, candidate_id: int, body: CandidateUpdate) -> CandidateOut:
    return service.update_candidate(db, candidate_id, body.model_dump(exclude_unset=True), user.id)


@router.delete("/candidates/{candidate_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_candidate(db: DB, user: CurrentUser, candidate_id: int) -> None:
    """Erases the candidate and their applications (GDPR Art. 17). The log keeps only field names, not values."""
    delete_entity(db, get_or_404(db, Candidate, candidate_id, "Candidate"), user_id=user.id, entity=service.CANDIDATE)


@router.get("/candidates/{candidate_id}/applications")
def list_candidate_applications(db: DB, _user: CurrentUser, candidate_id: int) -> list[ApplicationOut]:
    return service.list_applications_for_candidate(db, candidate_id)


@router.patch("/applications/{application_id}")
def update_application(db: DB, user: CurrentUser, application_id: int, body: ApplicationUpdate) -> ApplicationOut:
    return service.update_application(db, application_id, body.model_dump(exclude_unset=True), user.id)


@router.delete("/applications/{application_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_application(db: DB, user: CurrentUser, application_id: int) -> None:
    delete_entity(
        db, get_or_404(db, Application, application_id, "Application"), user_id=user.id, entity=service.APPLICATION
    )
