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


def apply_changes(obj: Base, data: dict[str, Any], merge: frozenset[str] = frozenset({"scores"})) -> dict[str, Any]:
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
