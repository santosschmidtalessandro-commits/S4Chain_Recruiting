from datetime import date

from sqlalchemy import JSON, Boolean, Date, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TimestampMixin
from app.core.personal import PersonalDataMixin


class Job(TimestampMixin, Base):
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


class Candidate(PersonalDataMixin, TimestampMixin, Base):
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
