"""Fictional sample records for demonstrations: python -m app.cli load-demo-data

Every name is clearly made up and every email address uses the reserved domain example.com. The command only
runs on a database without freelancers, staffing requests, jobs or candidates, so real data is never mixed with
sample data.
"""

from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.schemas import Schema
from app.freelancers import service as freelancers
from app.freelancers.models import Freelancer, StaffingRequest
from app.freelancers.scoring import COMPLIANCE_CHECKS
from app.recruiting import service as recruiting
from app.recruiting.models import Candidate, Job
from app.tenders import service as tenders
from app.tenders.models import Tender


class DemoResult(Schema):
    freelancers: int
    staffing_requests: int
    proposals: int
    jobs: int
    candidates: int
    applications: int
    opportunities: int


def _rating(value: int, keys: list[str]) -> dict[str, int]:
    return dict.fromkeys(keys, value)


FREELANCER_KEYS = [
    "technical_expertise",
    "project_references",
    "availability",
    "commercial_fit",
    "communication",
    "certifications",
]
CANDIDATE_KEYS = [
    "sap_it_expertise",
    "project_experience",
    "methodology",
    "communication",
    "teamwork",
    "languages",
    "motivation",
    "certifications",
]


def is_empty(db: Session) -> bool:
    return not any(
        db.scalar(select(func.count()).select_from(m)) for m in (Freelancer, StaffingRequest, Job, Candidate)
    )


def load(db: Session) -> DemoResult:
    """Adds the sample records. Raises ValueError if the database already holds people, requests or jobs."""
    if not is_empty(db):
        raise ValueError("Demo data is only loaded into a database without freelancers, requests, jobs or candidates.")
    today = clock.today()
    soon, past = today + timedelta(days=20), today - timedelta(days=5)
    base = {"legal_basis": "Legitimate interest", "privacy_notice_sent_on": today}

    pool = [
        {
            "name": "Sample Consultant A",
            "profile_type": "SAP functional",
            "sap_modules": ["EWM", "TM"],
            "skills": ["Warehouse design", "Cutover"],
            "languages": ["German", "English"],
            "location": "Hamburg",
            "work_mode": "Hybrid",
            "day_rate_eur": 950,
            "contract_model": "Direct contract",
            "available_from": today + timedelta(days=30),
            "availability_checked_on": today,
        },
        {
            "name": "Sample Consultant B",
            "profile_type": "SAP technical",
            "sap_modules": ["BTP"],
            "skills": ["ABAP", "Fiori", "Integration"],
            "languages": ["English"],
            "location": "Berlin",
            "work_mode": "Remote",
            "day_rate_eur": 900,
            "contract_model": "Via intermediary",
            "available_from": today,
            "availability_checked_on": today,
        },
        {
            "name": "Sample Consultant C",
            "profile_type": "Transformation / cutover",
            "sap_modules": ["S/4HANA"],
            "skills": ["Cutover", "Hypercare"],
            "languages": ["German", "English"],
            "location": "Munich",
            "work_mode": "On-site",
            "day_rate_eur": 1050,
            "contract_model": "Direct contract",
        },
        {
            "name": "Sample Consultant D",
            "profile_type": "Data migration",
            "sap_modules": ["S/4HANA"],
            "skills": ["Migration Cockpit", "KNIME"],
            "languages": ["German"],
            "location": "Cologne",
            "work_mode": "Remote",
            "day_rate_eur": 850,
            "retention_until": soon,
        },
        {
            "name": "Sample Consultant E",
            "profile_type": "Project and process consulting",
            "sap_modules": ["Signavio"],
            "skills": ["SAP Activate", "PMO"],
            "languages": ["German", "English"],
            "location": "Frankfurt",
            "work_mode": "Hybrid",
            "day_rate_eur": 1000,
        },
        {
            "name": "Sample Consultant F",
            "profile_type": "SAP functional",
            "sap_modules": ["FI/CO"],
            "skills": ["Group reporting"],
            "languages": ["German"],
            "location": "Stuttgart",
            "day_rate_eur": 920,
            "pool_status": "On hold",
            "retention_until": past,
        },
    ]
    fl = [freelancers.create_freelancer(db, {**base, **f}, None) for f in pool]  # type: ignore[arg-type]

    tenders.create_opportunity(
        db,
        {
            "title": "Sample: SAP EWM rollout support for a logistics group",
            "channel": "Supplier portal",
            "platform": "Sample supplier portal",
            "buyer": "Sample Logistics Group",
            "deadline": (today + timedelta(days=25)).isoformat(),
            "value_eur": 240000,
            "description": "Fictional opportunity from a supplier portal, entered by hand.",
        },
        None,
    )
    tender_ids = list(db.scalars(select(Tender.id).order_by(Tender.deadline_at.is_(None), Tender.deadline_at)))
    requests = [
        {
            "title": "SAP EWM consultant for S/4HANA rollout",
            "profile_type": "SAP functional",
            "sap_modules": ["EWM"],
            "start_date": today + timedelta(days=45),
            "duration_months": 9,
            "capacity_percent": 100,
            "client_day_rate_eur": 1200,
            "max_day_rate_eur": 1000,
            "language": "German",
            "tender_id": tender_ids[0] if tender_ids else None,
        },
        {
            "title": "Cutover manager for go-live",
            "profile_type": "Transformation / cutover",
            "start_date": today + timedelta(days=60),
            "duration_months": 4,
            "capacity_percent": 80,
            "client_day_rate_eur": 1300,
            "tender_id": tender_ids[1] if len(tender_ids) > 1 else None,
        },
    ]
    rq = [freelancers.create_request(db, r, None) for r in requests]  # type: ignore[arg-type]
    proposals = [
        (
            rq[0].id,
            {
                "freelancer_id": fl[0].id,
                "scores": _rating(4, FREELANCER_KEYS),
                "status": "Qualified",
                "mandatory_criteria_met": True,
                "compliance": dict.fromkeys(COMPLIANCE_CHECKS, True),
                "contractor_day_rate_eur": 950,
                "expenses_per_day_eur": 50,
            },
        ),
        (
            rq[0].id,
            {
                "freelancer_id": fl[1].id,
                "scores": {"technical_expertise": 3, "availability": 5},
                "status": "Contacted",
                "contractor_day_rate_eur": 900,
                "intermediary_fee_per_day_eur": 90,
                "compliance": {"status_review": True},
            },
        ),
        (
            rq[1].id,
            {
                "freelancer_id": fl[2].id,
                "scores": _rating(5, FREELANCER_KEYS),
                "status": "Submitted",
                "mandatory_criteria_met": True,
                "contractor_day_rate_eur": 1050,
                "expenses_per_day_eur": 80,
            },
        ),
    ]
    for rid, body in proposals:
        freelancers.create_proposal(db, rid, body, None)  # type: ignore[arg-type]

    jobs = [
        {
            "title": "Senior SAP EWM Consultant",
            "role_level": "Senior Consultant",
            "focus_areas": ["EWM", "TM"],
            "location": "Hamburg",
            "work_mode": "Hybrid",
            "mandatory_requirements": "Two S/4HANA EWM projects",
        },
        {
            "title": "SAP Data Migration Expert",
            "role_level": "Data Migration Expert",
            "focus_areas": ["Migration Cockpit", "KNIME"],
            "work_mode": "Remote",
        },
        {
            "title": "Junior SAP Consultant",
            "role_level": "Junior Consultant",
            "focus_areas": ["MM", "SD"],
            "headcount": 2,
            "location": "Berlin",
        },
    ]
    jb = [recruiting.create_job(db, j, None) for j in jobs]  # type: ignore[arg-type]
    people = [
        {
            "name": "Sample Candidate A",
            "role_interest": "Senior Consultant",
            "seniority": "Senior",
            "years_experience": 9,
            "expertise": ["EWM", "S/4HANA"],
            "interest": "High",
            "source": "LinkedIn",
        },
        {
            "name": "Sample Candidate B",
            "role_interest": "Senior Consultant",
            "seniority": "Professional",
            "years_experience": 6,
            "expertise": ["EWM", "TM"],
            "interest": "Medium",
            "source": "XING",
        },
        {
            "name": "Sample Candidate C",
            "role_interest": "Data Migration Expert",
            "seniority": "Senior",
            "years_experience": 11,
            "expertise": ["Migration Cockpit", "Syniti"],
            "interest": "High",
            "source": "Referral",
        },
        {
            "name": "Sample Candidate D",
            "role_interest": "Junior Consultant",
            "seniority": "Junior",
            "years_experience": 1,
            "expertise": ["MM"],
            "interest": "High",
            "source": "University",
        },
        {
            "name": "Sample Candidate E",
            "role_interest": "Junior Consultant",
            "seniority": "Junior",
            "expertise": ["SD"],
            "interest": "Unknown",
            "source": "Stepstone",
        },
        {
            "name": "Sample Candidate F",
            "role_interest": "Solution Architect / Developer",
            "seniority": "Lead",
            "years_experience": 14,
            "expertise": ["BTP", "ABAP"],
            "interest": "Low",
            "talent_pool": True,
            "source": "SAP Community",
        },
        {
            "name": "Sample Candidate G",
            "role_interest": "Cutover Manager",
            "seniority": "Senior",
            "expertise": ["Cutover"],
            "interest": "Medium",
            "talent_pool": True,
            "retention_until": soon,
        },
        {
            "name": "Sample Candidate H",
            "role_interest": "Process Consultant",
            "seniority": "Professional",
            "expertise": ["Signavio"],
            "interest": "Low",
            "retention_until": past,
        },
    ]
    cand_base = {"legal_basis": "Pre-contractual measures", "privacy_notice_sent_on": today}
    cd = [recruiting.create_candidate(db, {**cand_base, **c}, None) for c in people]  # type: ignore[arg-type]
    funnel = [
        "Identified",
        "Prequalified",
        "Contacted",
        "Response",
        "Initial interview",
        "Technical interview",
        "Offer",
    ]
    applications = [
        (
            jb[0].id,
            cd[0].id,
            "Technical interview",
            {"scores": _rating(4, CANDIDATE_KEYS), "mandatory_requirements_met": True},
        ),
        (jb[0].id, cd[1].id, "Initial interview", {"scores": _rating(3, CANDIDATE_KEYS)}),
        (jb[1].id, cd[2].id, "Offer", {"scores": _rating(5, CANDIDATE_KEYS), "mandatory_requirements_met": True}),
        (jb[2].id, cd[3].id, "Contacted", {"scores": {"motivation": 5, "languages": 4}}),
        (jb[2].id, cd[4].id, "Identified", {}),
    ]
    for jid, cid, stage, body in applications:
        created = recruiting.create_application(db, jid, {"candidate_id": cid, **body}, None)  # type: ignore[arg-type]
        for step in funnel[1 : funnel.index(stage) + 1]:
            recruiting.update_application(db, created.id, {"stage": step}, None)  # type: ignore[arg-type]
    return DemoResult(
        freelancers=len(fl),
        staffing_requests=len(rq),
        proposals=len(proposals),
        jobs=len(jb),
        candidates=len(cd),
        applications=len(applications),
        opportunities=1,
    )
