from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.crud import delete_entity, get_or_404
from app.core.deps import DB, CurrentUser, PageParams
from app.core.schemas import Page
from app.freelancers import service
from app.freelancers.models import Freelancer
from app.freelancers.schemas import FreelancerFields, FreelancerOut, FreelancerUpdate, PoolStatus, ProfileType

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
    """Erases the freelancer (GDPR Art. 17). The change log keeps only which fields existed, not their values."""
    delete_entity(
        db, get_or_404(db, Freelancer, freelancer_id, "Freelancer"), user_id=user.id, entity=service.FREELANCER
    )
