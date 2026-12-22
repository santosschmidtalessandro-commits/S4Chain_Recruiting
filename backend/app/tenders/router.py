from typing import Annotated

from fastapi import APIRouter, Body, HTTPException, Path, Query, status

from app.core.deps import DB, AdminUser, CurrentUser, PageParams
from app.core.schemas import Page
from app.tenders import service, ted
from app.tenders.schemas import (
    OPPORTUNITY_ID_PATTERN,
    AssessmentUpdate,
    Channel,
    ImportResult,
    NoticeKind,
    OpportunityFields,
    OpportunityUpdate,
    TenderIn,
    TenderOut,
    TenderStatus,
)

router = APIRouter(prefix="/tenders", tags=["Tenders"])
TenderId = Annotated[str, Path(pattern=OPPORTUNITY_ID_PATTERN)]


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
    channel: Channel | None = None,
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
        channel=channel,
    )
    return Page[TenderOut](items=items, total=total, limit=paging.limit, offset=paging.offset)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_opportunity(db: DB, user: CurrentUser, body: OpportunityFields) -> TenderOut:
    """Adds an opportunity from a source other than TED, such as a supplier portal or project board.

    It gets the number OPP-<n> and the same assessment, scoring and register as a TED notice.
    """
    return service.create_opportunity(db, body.model_dump(), user)


@router.patch("/{tender_id}")
def update_opportunity(db: DB, user: CurrentUser, tender_id: TenderId, body: OpportunityUpdate) -> TenderOut:
    """Changes an opportunity entered by hand. TED notices change only through the import (409)."""
    return service.update_opportunity(db, tender_id, body.model_dump(exclude_unset=True), user)


@router.delete("/{tender_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_opportunity(db: DB, user: CurrentUser, tender_id: TenderId) -> None:
    """Deletes an opportunity entered by hand. Linked staffing requests stay, without the link."""
    service.delete_opportunity(db, tender_id, user)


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


@router.post("/fetch-ted")
def fetch_ted(db: DB, user: AdminUser, days: Annotated[int, Query(ge=1, le=90)] = 7) -> ted.TedFetchResult:
    """Imports SAP notices published in the last `days` days directly from TED. Admins only."""
    try:
        return ted.fetch(db, user, days)
    except ted.TedError as error:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(error)) from error
