from typing import Annotated

from fastapi import APIRouter, Query

from app.core.deps import DB, CurrentUser
from app.kpis import service
from app.kpis.service import Kpis

router = APIRouter(tags=["Overview"])


@router.get("/kpis")
def kpis(
    db: DB, _user: CurrentUser, days: Annotated[int, Query(ge=1, le=366, description="Period ending today")] = 30
) -> Kpis:
    """Performance indicators of the three areas for the period, with the targets from the concept documents."""
    return service.kpis(db, days)
