from datetime import date, datetime
from typing import Any

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin, VersionMixin, utcnow
from app.core.personal import PersonalDataMixin


class Job(VersionMixin, TimestampMixin, Base):
    """A permanent position to fill."""

    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(300))
    role_level: Mapped[str] = mapped_column(String(40), index=True)
    focus_areas: Mapped[list[str]] = mapped_column(JSON, default=list)
    location: Mapped[str] = mapped_column(String(200), default="")
    work_mode: Mapped[str | None] = mapped_column(String(20))
    headcount: Mapped[int] = mapped_column(Integer, default=1)
    description: Mapped[str] = mapped_column(Text, default="")
    mandatory_requirements: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="Open", index=True)
    owner: Mapped[str] = mapped_column(String(300), default="")
    next_action: Mapped[str] = mapped_column(Text, default="")

    applications: Mapped[list["Application"]] = relationship(
        back_populates="job", cascade="all, delete-orphan", passive_deletes=True
    )


class Candidate(PersonalDataMixin, VersionMixin, TimestampMixin, Base):
    """A person considered for permanent employment, or kept in the talent pool."""

    __tablename__ = "candidates"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    email: Mapped[str | None] = mapped_column(String(254))
    phone: Mapped[str | None] = mapped_column(String(50))
    profile_url: Mapped[str | None] = mapped_column(String(2000))
    source: Mapped[str] = mapped_column(String(200), default="")
    location: Mapped[str] = mapped_column(String(200), default="")
    role_interest: Mapped[str | None] = mapped_column(String(40))
    seniority: Mapped[str | None] = mapped_column(String(20))
    years_experience: Mapped[int | None] = mapped_column(Integer)
    expertise: Mapped[list[str]] = mapped_column(JSON, default=list)
    languages: Mapped[list[str]] = mapped_column(JSON, default=list)
    qualifications: Mapped[str] = mapped_column(Text, default="")
    salary_expectation_eur: Mapped[int | None] = mapped_column(Integer)
    availability: Mapped[str] = mapped_column(String(200), default="")
    interest: Mapped[str] = mapped_column(String(20), default="Unknown")
    talent_pool: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    owner: Mapped[str] = mapped_column(String(300), default="")
    last_contact_on: Mapped[date | None] = mapped_column(Date)
    next_action: Mapped[str] = mapped_column(Text, default="")
    notes: Mapped[str] = mapped_column(Text, default="")

    applications: Mapped[list["Application"]] = relationship(
        back_populates="candidate", cascade="all, delete-orphan", passive_deletes=True
    )


class Application(VersionMixin, TimestampMixin, Base):
    """A candidate in the pipeline for one job, with ratings and stage."""

    __tablename__ = "applications"
    __table_args__ = (UniqueConstraint("job_id", "candidate_id", name="uq_application_job_candidate"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidates.id", ondelete="CASCADE"), index=True)
    scores: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    stage: Mapped[str] = mapped_column(String(30), default="Identified", index=True)
    mandatory_requirements_met: Mapped[bool | None] = mapped_column(Boolean)
    owner: Mapped[str] = mapped_column(String(300), default="")
    next_action: Mapped[str] = mapped_column(Text, default="")
    notes: Mapped[str] = mapped_column(Text, default="")

    job: Mapped[Job] = relationship(back_populates="applications", lazy="joined")
    candidate: Mapped[Candidate] = relationship(back_populates="applications", lazy="joined")
    stage_history: Mapped[list["ApplicationStage"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, order_by="ApplicationStage.at"
    )


class ApplicationStage(Base):
    """When an application entered a stage. Holds no personal data; deleted with the application."""

    __tablename__ = "application_stages"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id", ondelete="CASCADE"), index=True)
    stage: Mapped[str] = mapped_column(String(30), index=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
