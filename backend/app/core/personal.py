"""Fields every record with personal data carries (GDPR Art. 5, 6, 13/14, 17)."""

from datetime import date, timedelta
from typing import Literal

from sqlalchemy import Date, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core import clock
from app.core.config import get_settings
from app.core.schemas import Schema

LegalBasis = Literal["Consent", "Legitimate interest", "Pre-contractual measures", "Contract"]


class PersonalDataMixin:
    legal_basis: Mapped[str] = mapped_column(String(40))
    privacy_notice_sent_on: Mapped[date | None] = mapped_column(Date)
    retention_until: Mapped[date] = mapped_column(Date, index=True)


class PersonalDataFields(Schema):
    legal_basis: LegalBasis
    privacy_notice_sent_on: date | None = None
    retention_until: date | None = None


def default_retention() -> date:
    return clock.today() + timedelta(days=get_settings().retention_days)


def with_retention(data: dict) -> dict:
    """Sets the deletion date on new records that have none."""
    if data.get("retention_until") is None:
        data["retention_until"] = default_retention()
    return data
