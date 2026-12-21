"""Imports every model so the metadata is complete for migrations and tests."""

from app.auth.models import User
from app.core.audit import AuditEntry
from app.core.database import Base
from app.freelancers.models import Freelancer, Proposal, StaffingRequest
from app.tenders.models import Tender, TenderAssessment

__all__ = [
    "AuditEntry",
    "Base",
    "Freelancer",
    "Proposal",
    "StaffingRequest",
    "Tender",
    "TenderAssessment",
    "User",
]
