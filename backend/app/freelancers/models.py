from datetime import date

from sqlalchemy import JSON, Date, Float, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TimestampMixin
from app.core.personal import PersonalDataMixin


class Freelancer(PersonalDataMixin, TimestampMixin, Base):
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
    day_rate_eur: Mapped[float | None] = mapped_column(Float)
    contract_model: Mapped[str | None] = mapped_column(String(40))
    available_from: Mapped[date | None] = mapped_column(Date)
    availability_checked_on: Mapped[date | None] = mapped_column(Date)
    project_references: Mapped[str] = mapped_column(Text, default="")
    pool_status: Mapped[str] = mapped_column(String(20), default="Active", index=True)
    owner: Mapped[str] = mapped_column(String(300), default="")
    next_action: Mapped[str] = mapped_column(Text, default="")
    notes: Mapped[str] = mapped_column(Text, default="")
