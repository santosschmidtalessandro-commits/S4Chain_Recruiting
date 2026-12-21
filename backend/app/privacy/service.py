from datetime import date, timedelta
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import audit, clock
from app.core.schemas import Schema
from app.freelancers.models import Freelancer
from app.recruiting.models import Candidate

_PEOPLE = {"freelancer": Freelancer, "candidate": Candidate}


class DueRecord(Schema):
    type: Literal["freelancer", "candidate"]
    id: int
    name: str
    retention_until: date
    overdue: bool


class PurgeResult(Schema):
    freelancers: int
    candidates: int


def due(db: Session, within_days: int) -> list[DueRecord]:
    """Records whose deletion date has passed or falls within the given number of days."""
    today = clock.today()
    limit = today + timedelta(days=within_days)
    records = [
        DueRecord(
            type=kind,
            id=obj.id,
            name=obj.name,
            retention_until=obj.retention_until,
            overdue=obj.retention_until < today,
        )
        for kind, model in _PEOPLE.items()
        for obj in db.scalars(select(model).where(model.retention_until <= limit))
    ]
    return sorted(records, key=lambda r: (r.retention_until, r.type, r.id))


def purge(db: Session, user_id: int | None) -> PurgeResult:
    """Deletes every person whose deletion date has passed, with their proposals or applications."""
    today = clock.today()
    removed: dict[str, list[int]] = {}
    for kind, model in _PEOPLE.items():
        expired = list(db.scalars(select(model).where(model.retention_until < today)))
        removed[kind] = [obj.id for obj in expired]
        for obj in expired:
            db.delete(obj)
    audit.record(db, user_id=user_id, entity="privacy", entity_id="purge", action="purge", changes=removed)
    db.commit()
    return PurgeResult(freelancers=len(removed["freelancer"]), candidates=len(removed["candidate"]))
