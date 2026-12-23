from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, MoneyColumn, TimestampMixin, VersionMixin


class Tender(VersionMixin, TimestampMixin, Base):
    """An opportunity: a TED notice (key = notice number) or one entered by hand (key = OPP-<number>)."""

    __tablename__ = "tenders"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    short_name: Mapped[str] = mapped_column(String(300), default="")
    kind: Mapped[str] = mapped_column(String(20), index=True)
    channel: Mapped[str] = mapped_column(String(40), default="TED", index=True)
    title: Mapped[str] = mapped_column(Text)
    buyer: Mapped[str] = mapped_column(String(300), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    published: Mapped[date | None] = mapped_column(Date)
    deadline: Mapped[str] = mapped_column(String(16), default="")
    deadline_at: Mapped[datetime | None] = mapped_column(DateTime, index=True)
    deadline_moved_from: Mapped[str] = mapped_column(String(16), default="")
    value_eur: Mapped[Decimal | None] = mapped_column(MoneyColumn)
    sme_suitable: Mapped[bool | None] = mapped_column(Boolean)
    platform: Mapped[str] = mapped_column(String(300), default="")
    note: Mapped[str] = mapped_column(Text, default="")
    url: Mapped[str] = mapped_column(String(2000))
    fit: Mapped[int] = mapped_column(Integer, default=0)
    fit_reasons: Mapped[list[str]] = mapped_column(JSON, default=list)
    versions: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)

    assessment: Mapped["TenderAssessment | None"] = relationship(
        back_populates="tender", lazy="selectin", cascade="all, delete-orphan", passive_deletes=True
    )


class TenderAssessment(VersionMixin, TimestampMixin, Base):
    """The company's evaluation of a tender: ratings, status and opportunity register fields."""

    __tablename__ = "tender_assessments"

    tender_id: Mapped[str] = mapped_column(ForeignKey("tenders.id", ondelete="CASCADE"), primary_key=True)
    scores: Mapped[dict[str, int | None]] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="Identified", index=True)
    blocker: Mapped[str] = mapped_column(Text, default="")
    mandatory_criteria_met: Mapped[bool | None] = mapped_column(Boolean)
    owner: Mapped[str] = mapped_column(String(300), default="")
    next_action: Mapped[str] = mapped_column(Text, default="")
    follow_up_on: Mapped[date | None] = mapped_column(Date)
    favourite: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    sap_modules: Mapped[list[str]] = mapped_column(JSON, default=list)
    lot: Mapped[str] = mapped_column(String(300), default="")
    contact: Mapped[str] = mapped_column(String(300), default="")
    eligibility: Mapped[str] = mapped_column(Text, default="")
    available_consultants: Mapped[int | None] = mapped_column(Integer)
    revenue_potential_eur: Mapped[Decimal | None] = mapped_column(MoneyColumn)
    margin_percent: Mapped[float | None] = mapped_column(Float)

    tender: Mapped[Tender] = relationship(back_populates="assessment")
