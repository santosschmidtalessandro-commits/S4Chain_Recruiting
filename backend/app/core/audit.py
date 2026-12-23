"""Change log: who changed what and when."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.core.database import Base, utcnow


class AuditEntry(Base):
    __tablename__ = "audit_log"
    __table_args__ = (Index("ix_audit_entity", "entity", "entity_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    entity: Mapped[str] = mapped_column(String(40))
    entity_id: Mapped[str] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(20))
    changes: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


def _plain(value: Any) -> Any:
    if isinstance(value, date | datetime):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    return value


def record(
    db: Session,
    *,
    user_id: int | None,
    entity: str,
    entity_id: object,
    action: str,
    changes: dict[str, Any] | None = None,
    personal: bool = False,
) -> None:
    """Adds a log entry to the current transaction.

    For records with personal data only the names of the changed fields are kept, never their values,
    so deleting a person also removes their data from the log.
    """
    changes = changes or {}
    payload = {"fields": sorted(changes)} if personal else {k: _plain(v) for k, v in changes.items()}
    db.add(AuditEntry(user_id=user_id, entity=entity, entity_id=str(entity_id), action=action, changes=payload))
