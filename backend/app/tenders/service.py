from datetime import datetime
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.auth.models import User
from app.core import audit, clock
from app.core.audit import AuditEntry
from app.core.crud import apply_changes, check_version, get_or_404, paginate
from app.freelancers.models import StaffingRequest
from app.tenders.models import Tender, TenderAssessment
from app.tenders.schemas import NEXT_STATUSES, AssessmentFields, AssessmentOut, ImportResult, TenderIn, TenderOut
from app.tenders.scoring import evaluate

ENTITY = "tender"
_TENDER_FIELDS = (*TenderIn.model_fields, "channel", "version")
_ASSESSMENT_FIELDS = tuple(AssessmentFields.model_fields)


def parse_deadline(raw: str) -> datetime | None:
    """Deadlines are German local time. A date without a time is open until the end of that day."""
    if not raw:
        return None
    return datetime.fromisoformat(raw if "T" in raw else f"{raw}T23:59")


def to_out(tender: Tender, now: datetime) -> TenderOut:
    data = {name: getattr(tender, name) for name in _TENDER_FIELDS}
    assessment = AssessmentOut.model_validate(tender.assessment) if tender.assessment else AssessmentOut()
    return TenderOut(**data, assessment=assessment, score=evaluate(tender, tender.assessment, now))


def list_tenders(
    db: Session,
    *,
    limit: int,
    offset: int,
    q: str | None = None,
    status: str | None = None,
    kind: str | None = None,
    favourite: bool | None = None,
    open_only: bool = False,
    channel: str | None = None,
) -> tuple[list[TenderOut], int]:
    now = clock.now()
    stmt = select(Tender).outerjoin(TenderAssessment)
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(Tender.title.ilike(pattern), Tender.buyer.ilike(pattern), Tender.description.ilike(pattern))
        )
    if status == "Identified":
        stmt = stmt.where(or_(TenderAssessment.status == status, TenderAssessment.tender_id.is_(None)))
    elif status:
        stmt = stmt.where(TenderAssessment.status == status)
    if kind:
        stmt = stmt.where(Tender.kind == kind)
    if channel:
        stmt = stmt.where(Tender.channel == channel)
    if favourite is not None:
        stmt = stmt.where(
            TenderAssessment.favourite.is_(True)
            if favourite
            else or_(TenderAssessment.favourite.is_(False), TenderAssessment.tender_id.is_(None))
        )
    if open_only:
        stmt = stmt.where(or_(Tender.deadline_at.is_(None), Tender.deadline_at >= now))
    stmt = stmt.order_by(Tender.deadline_at.is_(None), Tender.deadline_at, Tender.id)
    items, total = paginate(db, stmt, limit, offset)
    return [to_out(t, now) for t in items], total


def get_tender(db: Session, tender_id: str) -> TenderOut:
    return to_out(get_or_404(db, Tender, tender_id, "Tender"), clock.now())


def update_assessment(db: Session, tender_id: str, data: dict[str, Any], user: User) -> TenderOut:
    tender = get_or_404(db, Tender, tender_id, "Tender")
    check_version(tender.assessment, data)
    current = tender.assessment.status if tender.assessment else "Identified"
    wanted = data.get("status", current)
    if wanted != current and wanted not in NEXT_STATUSES[current]:
        allowed = ", ".join(NEXT_STATUSES[current])
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"A tender cannot move from {current} to {wanted}. Possible next: {allowed}."
        )
    if tender.assessment is None:
        tender.assessment = TenderAssessment(tender_id=tender.id, scores={}, sap_modules=[])
    changed = apply_changes(tender.assessment, data)
    if changed:
        audit.record(db, user_id=user.id, entity=ENTITY, entity_id=tender.id, action="assess", changes=changed)
    db.commit()
    db.refresh(tender)
    return to_out(tender, clock.now())


# Opportunities entered by hand


MANUAL_PREFIX = "OPP-"


def _manual(db: Session, tender_id: str) -> Tender:
    tender = get_or_404(db, Tender, tender_id, "Tender")
    if tender.channel == "TED":
        raise HTTPException(status.HTTP_409_CONFLICT, "TED notices are changed only by the import")
    return tender


def _next_id(db: Session) -> str:
    numbers = [int(i[len(MANUAL_PREFIX) :]) for i in db.scalars(select(Tender.id).where(Tender.id.like("OPP-%")))]
    return f"{MANUAL_PREFIX}{max(numbers, default=0) + 1}"


def _manual_values(data: dict[str, Any]) -> dict[str, Any]:
    values = dict(data)
    if "url" in values:
        values["url"] = values["url"] or ""
    if "deadline" in values:
        values["deadline_at"] = parse_deadline(values["deadline"])
    return values


def create_opportunity(db: Session, data: dict[str, Any], user: User | None) -> TenderOut:
    values = _manual_values({"published": clock.today(), "url": None, **data})
    tender = Tender(id=_next_id(db), kind="competition", fit=0, fit_reasons=[], versions=[], **values)
    db.add(tender)
    db.flush()
    user_id = user.id if user else None
    audit.record(db, user_id=user_id, entity=ENTITY, entity_id=tender.id, action="create", changes=data)
    db.commit()
    db.refresh(tender)
    return to_out(tender, clock.now())


def update_opportunity(db: Session, tender_id: str, data: dict[str, Any], user: User) -> TenderOut:
    tender = _manual(db, tender_id)
    check_version(tender, data)
    changed = apply_changes(tender, _manual_values(data), merge=frozenset())
    if changed:
        audit.record(db, user_id=user.id, entity=ENTITY, entity_id=tender.id, action="update", changes=changed)
        db.commit()
        db.refresh(tender)
    return to_out(tender, clock.now())


def delete_opportunity(db: Session, tender_id: str, user: User) -> None:
    tender = _manual(db, tender_id)
    db.execute(update(StaffingRequest).where(StaffingRequest.tender_id == tender.id).values(tender_id=None))
    audit.record(db, user_id=user.id, entity=ENTITY, entity_id=tender.id, action="delete")
    db.delete(tender)
    db.commit()


def _copy_assessment(source: TenderAssessment, target_id: str) -> TenderAssessment:
    return TenderAssessment(tender_id=target_id, **{f: getattr(source, f) for f in _ASSESSMENT_FIELDS})


def import_tenders(db: Session, notices: list[TenderIn], user: User | None) -> ImportResult:
    """Adds or updates notices. Safe to repeat.

    TED gives an amended notice a new number and lists the older numbers under `versions`. The older entry is
    removed; its assessment, staffing requests and change history move to the newest number. A later import of an older
    version is ignored.
    """
    stored_versions = db.execute(select(Tender.id, Tender.versions)).all()
    outdated = {v["id"] for tid, versions in stored_versions for v in versions if v["id"] != tid} | {
        v.id for n in notices for v in n.versions if v.id != n.id
    }

    created = updated = replaced = ignored = 0
    for notice in notices:
        if notice.id in outdated:
            ignored += 1
            continue
        values = notice.model_dump()
        values["deadline_at"] = parse_deadline(notice.deadline)
        tender = db.get(Tender, notice.id)
        if tender is None:
            tender = Tender(**values)
            db.add(tender)
            created += 1
        elif apply_changes(tender, values, merge=frozenset()):
            updated += 1
        db.flush()

        for old_id in {v.id for v in notice.versions} - {notice.id}:
            old = db.get(Tender, old_id)
            if old is None:
                continue
            if old.assessment and tender.assessment is None:
                tender.assessment = _copy_assessment(old.assessment, tender.id)
            db.execute(update(StaffingRequest).where(StaffingRequest.tender_id == old_id).values(tender_id=tender.id))
            db.execute(
                update(AuditEntry)
                .where(AuditEntry.entity == ENTITY, AuditEntry.entity_id == old_id)
                .values(entity_id=tender.id)
            )
            db.delete(old)
            replaced += 1
            db.flush()

    result = ImportResult(created=created, updated=updated, replaced=replaced, ignored=ignored)
    audit.record(
        db,
        user_id=user.id if user else None,
        entity=ENTITY,
        entity_id="import",
        action="import",
        changes=result.model_dump(),
    )
    db.commit()
    return result
