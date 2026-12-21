from datetime import date
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.crud import create_entity, get_or_404, paginate, tag_filter, update_entity
from app.core.personal import with_retention
from app.freelancers.models import Freelancer
from app.freelancers.schemas import FreelancerOut

FREELANCER = "freelancer"


def list_freelancers(
    db: Session,
    *,
    limit: int,
    offset: int,
    q: str | None = None,
    profile_type: str | None = None,
    pool_status: str | None = None,
    sap_module: str | None = None,
    available_by: date | None = None,
) -> tuple[list[FreelancerOut], int]:
    stmt = select(Freelancer)
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Freelancer.name.ilike(pattern),
                Freelancer.location.ilike(pattern),
                tag_filter(Freelancer.skills, q.strip()),
            )
        )
    if profile_type:
        stmt = stmt.where(Freelancer.profile_type == profile_type)
    if pool_status:
        stmt = stmt.where(Freelancer.pool_status == pool_status)
    if sap_module:
        stmt = stmt.where(tag_filter(Freelancer.sap_modules, sap_module))
    if available_by:
        stmt = stmt.where(or_(Freelancer.available_from.is_(None), Freelancer.available_from <= available_by))
    items, total = paginate(db, stmt.order_by(Freelancer.name, Freelancer.id), limit, offset)
    return [FreelancerOut.model_validate(f) for f in items], total


def create_freelancer(db: Session, data: dict[str, Any], user_id: int) -> FreelancerOut:
    obj = create_entity(db, Freelancer, with_retention(data), user_id=user_id, entity=FREELANCER, personal=True)
    return FreelancerOut.model_validate(obj)


def update_freelancer(db: Session, freelancer_id: int, data: dict[str, Any], user_id: int) -> FreelancerOut:
    obj = get_or_404(db, Freelancer, freelancer_id, "Freelancer")
    return FreelancerOut.model_validate(update_entity(db, obj, data, user_id=user_id, entity=FREELANCER, personal=True))
