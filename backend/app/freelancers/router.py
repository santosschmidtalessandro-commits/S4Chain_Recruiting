from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.crud import delete_entity, get_or_404
from app.core.deps import DB, CurrentUser, PageParams
from app.core.schemas import Page
from app.freelancers import service
from app.freelancers.models import Freelancer, Proposal, StaffingRequest
from app.freelancers.schemas import (
    FreelancerFields,
    FreelancerOut,
    FreelancerUpdate,
    PoolStatus,
    ProfileType,
    ProposalCreate,
    ProposalOut,
    ProposalUpdate,
    RequestDetail,
    RequestFields,
    RequestOut,
    RequestStatus,
    RequestUpdate,
)
from app.tenders.schemas import OpportunityId

router = APIRouter(tags=["Freelancers"])


@router.get("/freelancers")
def list_freelancers(
    db: DB,
    _user: CurrentUser,
    paging: PageParams,
    q: Annotated[str | None, Query(max_length=200, description="Search in name, location and skills")] = None,
    profile_type: Annotated[ProfileType | None, Query(alias="profileType")] = None,
    pool_status: Annotated[PoolStatus | None, Query(alias="poolStatus")] = None,
    sap_module: Annotated[str | None, Query(alias="sapModule", max_length=80)] = None,
    available_by: Annotated[date | None, Query(alias="availableBy")] = None,
    availability_stale: Annotated[
        bool | None, Query(alias="availabilityStale", description="Availability not checked recently")
    ] = None,
) -> Page[FreelancerOut]:
    items, total = service.list_freelancers(
        db,
        limit=paging.limit,
        offset=paging.offset,
        q=q,
        profile_type=profile_type,
        pool_status=pool_status,
        sap_module=sap_module,
        available_by=available_by,
        availability_stale=availability_stale,
    )
    return Page[FreelancerOut](items=items, total=total, limit=paging.limit, offset=paging.offset)


@router.post("/freelancers", status_code=status.HTTP_201_CREATED)
def create_freelancer(db: DB, user: CurrentUser, body: FreelancerFields) -> FreelancerOut:
    """Adds a freelancer to the pool. The deletion date defaults to the configured retention period."""
    return service.create_freelancer(db, body.model_dump(), user.id)


@router.get("/freelancers/{freelancer_id}")
def get_freelancer(db: DB, _user: CurrentUser, freelancer_id: int) -> FreelancerOut:
    return FreelancerOut.model_validate(get_or_404(db, Freelancer, freelancer_id, "Freelancer"))


@router.patch("/freelancers/{freelancer_id}")
def update_freelancer(db: DB, user: CurrentUser, freelancer_id: int, body: FreelancerUpdate) -> FreelancerOut:
    return service.update_freelancer(db, freelancer_id, body.model_dump(exclude_unset=True), user.id)


@router.delete("/freelancers/{freelancer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_freelancer(db: DB, user: CurrentUser, freelancer_id: int) -> None:
    """Erases the freelancer and their proposals (GDPR Art. 17)."""
    delete_entity(
        db, get_or_404(db, Freelancer, freelancer_id, "Freelancer"), user_id=user.id, entity=service.FREELANCER
    )


@router.get("/freelancers/{freelancer_id}/proposals")
def list_freelancer_proposals(db: DB, _user: CurrentUser, freelancer_id: int) -> list[ProposalOut]:
    return service.list_proposals_for_freelancer(db, freelancer_id)


@router.get("/staffing-requests")
def list_requests(
    db: DB,
    _user: CurrentUser,
    paging: PageParams,
    status_: Annotated[RequestStatus | None, Query(alias="status")] = None,
    tender_id: Annotated[OpportunityId | None, Query(alias="tenderId")] = None,
) -> Page[RequestOut]:
    items, total = service.list_requests(
        db, limit=paging.limit, offset=paging.offset, status_=status_, tender_id=tender_id
    )
    return Page[RequestOut](items=items, total=total, limit=paging.limit, offset=paging.offset)


@router.post("/staffing-requests", status_code=status.HTTP_201_CREATED)
def create_request(db: DB, user: CurrentUser, body: RequestFields) -> RequestDetail:
    return service.create_request(db, body.model_dump(), user.id)


@router.get("/staffing-requests/{request_id}")
def get_request(db: DB, _user: CurrentUser, request_id: int) -> RequestDetail:
    """The request with its proposals, best score first."""
    return service.get_request(db, request_id)


@router.patch("/staffing-requests/{request_id}")
def update_request(db: DB, user: CurrentUser, request_id: int, body: RequestUpdate) -> RequestDetail:
    return service.update_request(db, request_id, body.model_dump(exclude_unset=True), user.id)


@router.delete("/staffing-requests/{request_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_request(db: DB, user: CurrentUser, request_id: int) -> None:
    delete_entity(
        db, get_or_404(db, StaffingRequest, request_id, "Staffing request"), user_id=user.id, entity=service.REQUEST
    )


@router.post("/staffing-requests/{request_id}/proposals", status_code=status.HTTP_201_CREATED)
def create_proposal(db: DB, user: CurrentUser, request_id: int, body: ProposalCreate) -> ProposalOut:
    return service.create_proposal(db, request_id, body.model_dump(), user.id)


@router.patch("/proposals/{proposal_id}")
def update_proposal(db: DB, user: CurrentUser, proposal_id: int, body: ProposalUpdate) -> ProposalOut:
    return service.update_proposal(db, proposal_id, body.model_dump(exclude_unset=True), user.id)


@router.delete("/proposals/{proposal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_proposal(db: DB, user: CurrentUser, proposal_id: int) -> None:
    delete_entity(db, get_or_404(db, Proposal, proposal_id, "Proposal"), user_id=user.id, entity=service.PROPOSAL)
