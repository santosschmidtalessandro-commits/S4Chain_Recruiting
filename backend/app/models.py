"""Imports every model so the metadata is complete for migrations and tests."""

from app.core.database import Base
from app.tenders.models import Tender, TenderAssessment

__all__ = ["Base", "Tender", "TenderAssessment"]
