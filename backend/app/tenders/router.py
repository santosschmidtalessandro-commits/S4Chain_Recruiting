from typing import Annotated

from fastapi import APIRouter, Body, Path, Query

from app.core.deps import DB, CurrentUser, PageParams
from app.core.schemas import Page
from app.tenders import service
from app.tenders.schemas import AssessmentUpdate, ImportResult, NoticeKind, TenderIn, TenderOut, TenderStatus

router = APIRouter(prefix="/tenders", tags=["Tenders"])
TenderId = Annotated[str, Path(pattern=r"^\d{1,10}-\d{4}$")]


@router.get("")
def list_tenders(
    db: DB,
    _user: CurrentUser,
    paging: PageParams,
    q: Annotated[str | None, Query(max_length=200, description="Search in title, buyer and description")] = None,
    status: TenderStatus | None = None,
    kind: NoticeKind | None = None,
    favourite: bool | None = None,
    open_only: Annotated[bool, Query(alias="openOnly", description="Hide tenders whose deadline has passed")] = False,
) -> Page[TenderOut]:
    """Tenders sorted by deadline, each with its assessment and suggested decision."""
    items, total = service.list_tenders(
        db,
        limit=paging.limit,
        offset=paging.offset,
        q=q,
        status=status,
        kind=kind,
        favourite=favourite,
        open_only=open_only,
    )
    return Page[TenderOut](items=items, total=total, limit=paging.limit, offset=paging.offset)


@router.get("/{tender_id}")
def get_tender(db: DB, _user: CurrentUser, tender_id: TenderId) -> TenderOut:
    return service.get_tender(db, tender_id)


@router.patch("/{tender_id}/assessment")
def update_assessment(db: DB, user: CurrentUser, tender_id: TenderId, body: AssessmentUpdate) -> TenderOut:
    """Changes only the fields that are sent. Concurrent edits of different fields are both kept."""
    return service.update_assessment(db, tender_id, body.model_dump(exclude_unset=True), user)


@router.post("/import")
def import_tenders(
    db: DB, user: CurrentUser, notices: Annotated[list[TenderIn], Body(max_length=5000)]
) -> ImportResult:
    """Adds or updates notices from a TED export. Existing assessments are kept."""
    return service.import_tenders(db, notices, user)
