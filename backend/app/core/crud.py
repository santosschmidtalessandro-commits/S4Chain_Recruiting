"""Small helpers shared by the area services."""

from typing import Any, TypeVar

from fastapi import HTTPException, status
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.core.database import Base

M = TypeVar("M", bound=Base)


def get_or_404(db: Session, model: type[M], key: object, what: str) -> M:
    obj = db.get(model, key)
    if obj is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{what} not found")
    return obj


def apply_changes(
    obj: Base, data: dict[str, Any], merge: frozenset[str] = frozenset({"scores", "compliance"})
) -> dict[str, Any]:
    """Sets the given fields and returns what actually changed. Dict fields in `merge` are merged key by key."""
    changed: dict[str, Any] = {}
    for key, value in data.items():
        if key in merge and isinstance(value, dict):
            value = {**(getattr(obj, key) or {}), **value}
        if getattr(obj, key) != value:
            setattr(obj, key, value)
            changed[key] = value
    return changed


def paginate(db: Session, stmt: Select, limit: int, offset: int) -> tuple[list[Any], int]:
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    items = list(db.scalars(stmt.limit(limit).offset(offset)).unique())
    return items, total


STALE = "Someone else saved a change to this record after you loaded it. Reload it and make your change again."


def check_version(obj: object | None, data: dict[str, Any]) -> None:
    """Takes `version` out of the change and refuses the change if the record has moved on since that version.

    Without `version` the change is applied as before (last save wins).
    """
    expected = data.pop("version", None)
    current = getattr(obj, "version", 0) if obj is not None else 0
    if expected is not None and expected != current:
        raise HTTPException(status.HTTP_409_CONFLICT, f"{STALE} (Your version: {expected}, current: {current}.)")


def create_entity(
    db: Session, model: type[M], data: dict[str, Any], *, user_id: int, entity: str, personal: bool = False
) -> M:
    from app.core import audit

    obj = model(**data)
    db.add(obj)
    db.flush()
    audit.record(db, user_id=user_id, entity=entity, entity_id=obj.id, action="create", changes=data, personal=personal)
    db.commit()
    db.refresh(obj)
    return obj


def update_entity(db: Session, obj: M, data: dict[str, Any], *, user_id: int, entity: str, personal: bool = False) -> M:
    from app.core import audit

    check_version(obj, data)
    changed = apply_changes(obj, data)
    if changed:
        audit.record(
            db, user_id=user_id, entity=entity, entity_id=obj.id, action="update", changes=changed, personal=personal
        )
        db.commit()
        db.refresh(obj)
    return obj


def delete_entity(db: Session, obj: Base, *, user_id: int, entity: str) -> None:
    from app.core import audit

    audit.record(db, user_id=user_id, entity=entity, entity_id=obj.id, action="delete")
    db.delete(obj)
    db.commit()


def tag_filter(column: Any, value: str) -> Any:
    """Matches a value inside a JSON list column on SQLite and PostgreSQL."""
    from sqlalchemy import String, cast

    return cast(column, String).ilike(f'%"{value}"%')
