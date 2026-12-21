from typing import Annotated

from fastapi import APIRouter, Query

from app.core.deps import DB, AdminUser, CurrentUser
from app.privacy import service
from app.privacy.service import DueRecord, PurgeResult

router = APIRouter(prefix="/privacy", tags=["Privacy"])


@router.get("/due")
def due_for_deletion(
    db: DB, _user: CurrentUser, within_days: Annotated[int, Query(alias="withinDays", ge=0, le=365)] = 30
) -> list[DueRecord]:
    """Freelancers and candidates whose deletion date has passed or is coming up."""
    return service.due(db, within_days)


@router.post("/purge")
def purge_expired(db: DB, user: AdminUser) -> PurgeResult:
    """Deletes everyone whose deletion date has passed. Administrators only."""
    return service.purge(db, user.id)
