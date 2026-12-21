"""Cross-area endpoints. Today: the change log."""

from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.auth.models import User
from app.core.audit import AuditEntry
from app.core.deps import DB, CurrentUser, PageParams
from app.core.schemas import Page, Schema

router = APIRouter(tags=["Overview"])


class AuditOut(Schema):
    id: int
    at: datetime
    username: str | None
    entity: str
    entity_id: str
    action: str
    changes: dict[str, Any]


@router.get("/audit")
def audit_log(
    db: DB,
    _user: CurrentUser,
    paging: PageParams,
    entity: Annotated[str | None, Query(max_length=40)] = None,
    entity_id: Annotated[str | None, Query(alias="entityId", max_length=64)] = None,
) -> Page[AuditOut]:
    """Who changed what and when, newest first."""
    stmt = select(AuditEntry, User.username).outerjoin(User, User.id == AuditEntry.user_id)
    if entity:
        stmt = stmt.where(AuditEntry.entity == entity)
    if entity_id:
        stmt = stmt.where(AuditEntry.entity_id == entity_id)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.execute(
        stmt.order_by(AuditEntry.at.desc(), AuditEntry.id.desc()).limit(paging.limit).offset(paging.offset)
    )
    items = [
        AuditOut(
            id=e.id, at=e.at, username=name, entity=e.entity, entity_id=e.entity_id, action=e.action, changes=e.changes
        )
        for e, name in rows
    ]
    return Page[AuditOut](items=items, total=total, limit=paging.limit, offset=paging.offset)
