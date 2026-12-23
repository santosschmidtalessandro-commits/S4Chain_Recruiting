from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, Boolean, Date, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, MoneyColumn, TimestampMixin, VersionMixin
from app.core.personal import PersonalDataMixin


class Freelancer(PersonalDataMixin, VersionMixin, TimestampMixin, Base):
    """An independent consultant in the contractor pool."""

    __tablename__ = "freelancers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    email: Mapped[str | None] = mapped_column(String(254))
    phone: Mapped[str | None] = mapped_column(String(50))
    profile_url: Mapped[str | None] = mapped_column(String(2000))
    source: Mapped[str] = mapped_column(String(200), default="")
    profile_type: Mapped[str] = mapped_column(String(40), index=True)
    sap_modules: Mapped[list[str]] = mapped_column(JSON, default=list)
    skills: Mapped[list[str]] = mapped_column(JSON, default=list)
    languages: Mapped[list[str]] = mapped_column(JSON, default=list)
    certifications: Mapped[list[str]] = mapped_column(JSON, default=list)
    location: Mapped[str] = mapped_column(String(200), default="")
    work_mode: Mapped[str | None] = mapped_column(String(20))
    day_rate_eur: Mapped[Decimal | None] = mapped_column(MoneyColumn)
    contract_model: Mapped[str | None] = mapped_column(String(40))
    available_from: Mapped[date | None] = mapped_column(Date)
    availability_checked_on: Mapped[date | None] = mapped_column(Date)
    project_references: Mapped[str] = mapped_column(Text, default="")
    pool_status: Mapped[str] = mapped_column(String(20), default="Active", index=True)
    owner: Mapped[str] = mapped_column(String(300), default="")
    next_action: Mapped[str] = mapped_column(Text, default="")
    notes: Mapped[str] = mapped_column(Text, default="")

    proposals: Mapped[list["Proposal"]] = relationship(
        back_populates="freelancer", cascade="all, delete-orphan", passive_deletes=True
    )


class StaffingRequest(VersionMixin, TimestampMixin, Base):
    """A project role to fill, optionally for a tender."""

    __tablename__ = "staffing_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(300))
    tender_id: Mapped[str | None] = mapped_column(ForeignKey("tenders.id", ondelete="SET NULL"), index=True)
    profile_type: Mapped[str] = mapped_column(String(40))
    sap_modules: Mapped[list[str]] = mapped_column(JSON, default=list)
    scope: Mapped[str] = mapped_column(Text, default="")
    mandatory_criteria: Mapped[str] = mapped_column(Text, default="")
    desirable_criteria: Mapped[str] = mapped_column(Text, default="")
    start_date: Mapped[date | None] = mapped_column(Date)
    duration_months: Mapped[int | None] = mapped_column(Integer)
    capacity_percent: Mapped[int | None] = mapped_column(Integer)
    location: Mapped[str] = mapped_column(String(200), default="")
    work_mode: Mapped[str | None] = mapped_column(String(20))
    language: Mapped[str] = mapped_column(String(100), default="")
    client_day_rate_eur: Mapped[Decimal | None] = mapped_column(MoneyColumn)
    max_day_rate_eur: Mapped[Decimal | None] = mapped_column(MoneyColumn)
    status: Mapped[str] = mapped_column(String(20), default="Open", index=True)
    owner: Mapped[str] = mapped_column(String(300), default="")
    next_action: Mapped[str] = mapped_column(Text, default="")

    proposals: Mapped[list["Proposal"]] = relationship(
        back_populates="request", cascade="all, delete-orphan", passive_deletes=True
    )


class Proposal(VersionMixin, TimestampMixin, Base):
    """A freelancer considered for a staffing request, with ratings and approval gates."""

    __tablename__ = "proposals"
    __table_args__ = (UniqueConstraint("request_id", "freelancer_id", name="uq_proposal_request_freelancer"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("staffing_requests.id", ondelete="CASCADE"), index=True)
    freelancer_id: Mapped[int] = mapped_column(ForeignKey("freelancers.id", ondelete="CASCADE"), index=True)
    scores: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="Identified", index=True)
    mandatory_criteria_met: Mapped[bool | None] = mapped_column(Boolean)
    compliance: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    contractor_day_rate_eur: Mapped[Decimal | None] = mapped_column(MoneyColumn)
    expenses_per_day_eur: Mapped[Decimal | None] = mapped_column(MoneyColumn)
    intermediary_fee_per_day_eur: Mapped[Decimal | None] = mapped_column(MoneyColumn)
    billing_model: Mapped[str | None] = mapped_column(String(20))
    hours_per_day: Mapped[float | None] = mapped_column(Float)
    payment_terms_days: Mapped[int | None] = mapped_column(Integer)
    owner: Mapped[str] = mapped_column(String(300), default="")
    next_action: Mapped[str] = mapped_column(Text, default="")
    notes: Mapped[str] = mapped_column(Text, default="")

    request: Mapped[StaffingRequest] = relationship(back_populates="proposals", lazy="joined")
    freelancer: Mapped[Freelancer] = relationship(back_populates="proposals", lazy="joined")
