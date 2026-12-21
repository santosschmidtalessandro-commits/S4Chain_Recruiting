from typing import get_args

import streamlit as st

from app.core.personal import LegalBasis
from app.freelancers.schemas import (
    BillingModel,
    ContractModel,
    PoolStatus,
    ProfileType,
    ProposalStatus,
    RequestStatus,
    WorkMode,
)
from app.freelancers.scoring import SCORECARD
from demo import api
from demo.ui import (
    day,
    delete_button,
    number,
    pick,
    privacy_fields,
    ratings,
    run,
    save_changes,
    save_new,
    score_text,
    selected_row,
    tags,
)

PROFILES, POOL, WORK = list(get_args(ProfileType)), list(get_args(PoolStatus)), list(get_args(WorkMode))
CONTRACTS, REQUEST_STATES = list(get_args(ContractModel)), list(get_args(RequestStatus))
PROPOSAL_STATES, BASES = list(get_args(ProposalStatus)), list(get_args(LegalBasis))
BILLING = list(get_args(BillingModel))
CHECKS = {
    "statusReview": "Independent status (§ 7a SGB IV)",
    "agencyWorkReview": "No temporary agency work (AÜG)",
    "contractReview": "Contract reviewed",
    "clientApproval": "Client approved",
    "privacyReview": "Privacy cleared",
    "evidenceReview": "Evidence complete",
}
CARD = {
    "criteria": [{"key": c.key, "label": c.label, "weight": c.weight} for c in SCORECARD.criteria],
    "minimum": SCORECARD.minimum,
    "maximum": SCORECARD.maximum,
}


def page() -> None:
    st.title("Freelancers")
    pool, requests = st.tabs(["Contractor pool", "Staffing requests"])
    with pool:
        pool_tab()
    with requests:
        requests_tab()


# Contractor pool


def freelancer_form(before: dict, key: str) -> dict:
    c = st.columns(3)
    after = {
        "name": c[0].text_input("Name", before.get("name", ""), key=f"{key}-name"),
        "email": c[1].text_input("Email", before.get("email") or "", key=f"{key}-email") or None,
        "phone": c[2].text_input("Phone", before.get("phone") or "", key=f"{key}-phone") or None,
    }
    c = st.columns(3)
    with c[0]:
        after["profileType"] = pick("Profile", PROFILES, before.get("profileType"), f"{key}-profile", optional=True)
    after["profileUrl"] = c[1].text_input("Profile link", before.get("profileUrl") or "", key=f"{key}-url") or None
    after["source"] = c[2].text_input("Source", before.get("source", ""), key=f"{key}-source")
    c = st.columns(3)
    with c[0]:
        after["sapModules"] = tags("SAP modules", before.get("sapModules", []), f"{key}-modules")
    with c[1]:
        after["skills"] = tags("Skills", before.get("skills", []), f"{key}-skills")
    with c[2]:
        after["languages"] = tags("Languages", before.get("languages", []), f"{key}-lang")
    c = st.columns(4)
    with c[0]:
        after["dayRateEur"] = number("Day rate (EUR)", before.get("dayRateEur"), f"{key}-rate")
    with c[1]:
        after["availableFrom"] = day("Available from", before.get("availableFrom"), f"{key}-avail")
    with c[2]:
        after["workMode"] = pick("Work mode", WORK, before.get("workMode"), f"{key}-mode", optional=True)
    with c[3]:
        after["contractModel"] = pick(
            "Contract model", CONTRACTS, before.get("contractModel"), f"{key}-contract", optional=True
        )
    c = st.columns(3)
    after["location"] = c[0].text_input("Location", before.get("location", ""), key=f"{key}-loc")
    with c[1]:
        after["poolStatus"] = pick("Pool status", POOL, before.get("poolStatus", "Active"), f"{key}-pool")
    with c[2]:
        after["availabilityCheckedOn"] = day(
            "Availability checked on", before.get("availabilityCheckedOn"), f"{key}-checked"
        )
    after["projectReferences"] = st.text_area(
        "Project references", before.get("projectReferences", ""), key=f"{key}-refs"
    )
    c = st.columns(2)
    after["owner"] = c[0].text_input("Owner", before.get("owner", ""), key=f"{key}-owner")
    after["nextAction"] = c[1].text_input("Next action", before.get("nextAction", ""), key=f"{key}-next")
    after.update(privacy_fields(before, key, BASES))
    return after


def pool_tab() -> None:
    with st.expander("Add a freelancer"):
        key = f"new-fl-{st.session_state.get('v-new-fl', 0)}"
        with st.form(key):
            body = freelancer_form({}, key)
            if st.form_submit_button("Add to pool", type="primary"):
                save_new(
                    "/freelancers",
                    body,
                    "Freelancer added",
                    "v-new-fl",
                    {"name": "Name", "profileType": "Profile", "legalBasis": "Legal basis"},
                )

    c = st.columns([3, 2, 2, 2, 2])
    q = c[0].text_input("Search", placeholder="Name, location or skill", key="fl-q")
    profile = c[1].selectbox("Profile", [None, *PROFILES], format_func=lambda v: v or "All", key="fl-profile")
    module = c[2].text_input("SAP module", key="fl-module")
    status = c[3].selectbox("Pool status", [None, *POOL], format_func=lambda v: v or "All", key="fl-status")
    stale = c[4].toggle("Check availability", key="fl-stale", help="Availability not checked in the last 60 days")
    data = run(
        lambda: api.get(
            "/freelancers",
            limit=200,
            q=q,
            profileType=profile,
            sapModule=module,
            poolStatus=status,
            availabilityStale=True if stale else None,
        )
    )
    if not data:
        return
    items = data["items"]
    event = st.dataframe(
        [
            {
                "Name": f["name"],
                "Profile": f["profileType"],
                "SAP modules": ", ".join(f["sapModules"]),
                "Day rate (EUR)": f["dayRateEur"],
                "Available from": f["availableFrom"],
                "Availability": "Check again" if f["availabilityStale"] else "Recent",
                "Status": f["poolStatus"],
                "Delete by": f["retentionUntil"],
            }
            for f in items
        ],
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key="fl-table",
    )
    st.caption(f"{data['total']} freelancers. Select a row to edit.")
    selected = selected_row(event, items)
    if not selected:
        return
    fid = selected["id"]
    st.subheader(selected["name"])
    key = f"fl-{fid}-{st.session_state.get(f'v-fl-{fid}', 0)}"
    with st.form(key):
        after = freelancer_form(selected, key)
        if st.form_submit_button("Save", type="primary"):
            save_changes(f"/freelancers/{fid}", selected, after, "Freelancer saved", f"v-fl-{fid}")
    proposals = run(lambda: api.get(f"/freelancers/{fid}/proposals"))
    if proposals:
        st.markdown("**Proposed for**")
        st.dataframe(
            [
                {"Request": p["request"]["title"], "Status": p["status"], "Points": score_text(p["score"])}
                for p in proposals
            ],
            hide_index=True,
        )
    delete_button(f"/freelancers/{fid}", "freelancer", f"del-fl-{fid}")


# Staffing requests


def request_form(before: dict, key: str, tenders: dict[str, str]) -> dict:
    after = {"title": st.text_input("Title", before.get("title", ""), key=f"{key}-title")}
    c = st.columns(2)
    with c[0]:
        after["profileType"] = pick("Profile", PROFILES, before.get("profileType"), f"{key}-profile", optional=True)
    with c[1]:
        after["tenderId"] = st.selectbox(
            "Tender",
            [None, *tenders],
            [None, *tenders].index(before.get("tenderId")) if before.get("tenderId") in tenders else 0,
            format_func=lambda v: "None" if v is None else tenders[v][:90],
            key=f"{key}-tender",
        )
    after["sapModules"] = tags("SAP modules", before.get("sapModules", []), f"{key}-modules")
    after["scope"] = st.text_area("Scope", before.get("scope", ""), key=f"{key}-scope")
    c = st.columns(2)
    after["mandatoryCriteria"] = c[0].text_area(
        "Mandatory criteria", before.get("mandatoryCriteria", ""), key=f"{key}-mand"
    )
    after["desirableCriteria"] = c[1].text_area(
        "Desirable criteria", before.get("desirableCriteria", ""), key=f"{key}-des"
    )
    c = st.columns(4)
    with c[0]:
        after["startDate"] = day("Start", before.get("startDate"), f"{key}-start")
    with c[1]:
        after["durationMonths"] = st.number_input(
            "Duration (months)", 1, 120, before.get("durationMonths"), key=f"{key}-dur", placeholder="–"
        )
    with c[2]:
        after["capacityPercent"] = st.number_input(
            "Capacity (%)", 1, 100, before.get("capacityPercent"), key=f"{key}-cap", placeholder="–"
        )
    with c[3]:
        after["status"] = pick("Status", REQUEST_STATES, before.get("status", "Open"), f"{key}-status")
    c = st.columns(4)
    with c[0]:
        after["clientDayRateEur"] = number("Client day rate (EUR)", before.get("clientDayRateEur"), f"{key}-client")
    with c[1]:
        after["maxDayRateEur"] = number("Max. contractor rate (EUR)", before.get("maxDayRateEur"), f"{key}-max")
    after["location"] = c[2].text_input("Location", before.get("location", ""), key=f"{key}-loc")
    after["language"] = c[3].text_input("Language", before.get("language", ""), key=f"{key}-lang")
    c = st.columns(2)
    after["owner"] = c[0].text_input("Owner", before.get("owner", ""), key=f"{key}-owner")
    after["nextAction"] = c[1].text_input("Next action", before.get("nextAction", ""), key=f"{key}-next")
    return after


def requests_tab() -> None:
    tender_list = run(lambda: api.get("/tenders", limit=200, openOnly=True)) or {"items": []}
    tenders = {t["id"]: f"{t['id']}: {t['title']}" for t in tender_list["items"]}
    with st.expander("New staffing request"):
        key = f"new-req-{st.session_state.get('v-new-req', 0)}"
        with st.form(key):
            body = request_form({}, key, tenders)
            if st.form_submit_button("Create request", type="primary"):
                save_new(
                    "/staffing-requests",
                    body,
                    "Request created",
                    "v-new-req",
                    {"title": "Title", "profileType": "Profile"},
                )

    status = st.selectbox("Status", [None, *REQUEST_STATES], 1, format_func=lambda v: v or "All", key="req-status")
    data = run(lambda: api.get("/staffing-requests", limit=200, status=status))
    if not data:
        return
    items = data["items"]
    event = st.dataframe(
        [
            {
                "Request": r["title"],
                "Profile": r["profileType"],
                "Tender": r["tenderId"] or "",
                "Start": r["startDate"],
                "Client rate (EUR)": r["clientDayRateEur"],
                "Status": r["status"],
                "Proposals": r["proposalCount"],
            }
            for r in items
        ],
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key="req-table",
    )
    selected = selected_row(event, items)
    if not selected:
        st.caption("Select a request to see and rate its proposals.")
        return
    request_detail(selected["id"], tenders)


def request_detail(rid: int, tenders: dict[str, str]) -> None:
    req = run(lambda: api.get(f"/staffing-requests/{rid}"))
    if not req:
        return
    st.subheader(req["title"])
    with st.expander("Edit request"):
        key = f"req-{rid}-{st.session_state.get(f'v-req-{rid}', 0)}"
        with st.form(key):
            after = request_form(req, key, tenders)
            if st.form_submit_button("Save", type="primary"):
                save_changes(f"/staffing-requests/{rid}", req, after, "Request saved", f"v-req-{rid}")
        delete_button(f"/staffing-requests/{rid}", "request", f"del-req-{rid}")

    st.markdown("**Proposals, best score first**")
    proposals = req["proposals"]
    event = st.dataframe(
        [
            {
                "Freelancer": p["freelancer"]["name"],
                "Points": score_text(p["score"]),
                "Assessment": p["score"]["label"],
                "Status": p["status"],
                "Margin (%)": p["commercials"]["marginPercent"],
                "Ready for approval": "Yes" if p["readyForApproval"] else "No",
            }
            for p in proposals
        ],
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key=f"prop-table-{rid}",
    )
    pool = run(lambda: api.get("/freelancers", limit=200, poolStatus="Active")) or {"items": []}
    taken = {p["freelancer"]["id"] for p in proposals}
    choices = {f["id"]: f"{f['name']} ({f['profileType']})" for f in pool["items"] if f["id"] not in taken}
    c = st.columns([3, 1])
    pick_id = c[0].selectbox(
        "Propose a freelancer",
        [None, *choices],
        format_func=lambda v: choices.get(v, "–"),
        key=f"propose-{rid}-{st.session_state.get(f'v-req-{rid}', 0)}",
    )
    if c[1].button("Propose", disabled=pick_id is None, key=f"propose-btn-{rid}"):
        save_new(
            f"/staffing-requests/{rid}/proposals", {"freelancerId": pick_id}, "Freelancer proposed", f"v-req-{rid}"
        )

    selected = selected_row(event, proposals)
    if selected:
        proposal_form(selected)


def proposal_form(p: dict) -> None:
    pid = p["id"]
    st.markdown(
        f"**Assess {p['freelancer']['name']}**: {p['score']['label']}, {score_text(p['score'])} points. "
        f"{p['score']['reason']}."
    )
    key = f"prop-{pid}-{st.session_state.get(f'v-prop-{pid}', 0)}"
    with st.form(key):
        left, right = st.columns(2)
        with left:
            after = {"scores": ratings(CARD, p["scores"], key)}
            st.markdown("**Compliance checks before approval**")
            after["compliance"] = {
                camel: pick(label, [True, False], p["compliance"].get(camel), f"{key}-{camel}", optional=True)
                for camel, label in CHECKS.items()
            }
        with right:
            after["status"] = pick("Status", PROPOSAL_STATES, p["status"], f"{key}-status")
            after["mandatoryCriteriaMet"] = pick(
                "Mandatory criteria met", [True, False], p["mandatoryCriteriaMet"], f"{key}-mand", optional=True
            )
            after["contractorDayRateEur"] = number(
                "Contractor day rate (EUR)", p["contractorDayRateEur"], f"{key}-rate"
            )
            c = st.columns(2)
            with c[0]:
                after["expensesPerDayEur"] = number(
                    "Expenses per day (EUR)", p["expensesPerDayEur"], f"{key}-exp", 10.0
                )
            with c[1]:
                after["intermediaryFeePerDayEur"] = number(
                    "Intermediary fee per day (EUR)", p["intermediaryFeePerDayEur"], f"{key}-fee", 10.0
                )
            c = st.columns(3)
            with c[0]:
                after["billingModel"] = pick("Billing", BILLING, p["billingModel"], f"{key}-bill", optional=True)
            with c[1]:
                after["hoursPerDay"] = st.number_input(
                    "Hours per day", 0.5, 24.0, p["hoursPerDay"], 0.5, key=f"{key}-hours", placeholder="–"
                )
            with c[2]:
                after["paymentTermsDays"] = st.number_input(
                    "Payment terms (days)", 0, 365, p["paymentTermsDays"], key=f"{key}-terms", placeholder="–"
                )
            after["owner"] = st.text_input("Owner", p["owner"], key=f"{key}-owner")
            after["nextAction"] = st.text_input("Next action", p["nextAction"], key=f"{key}-next")
            after["notes"] = st.text_area("Notes", p["notes"], key=f"{key}-notes")
        if st.form_submit_button("Save assessment", type="primary"):
            save_changes(f"/proposals/{pid}", p, after, "Assessment saved", f"v-prop-{pid}")
    m = p["commercials"]
    if m["contributionPerDayEur"] is not None:
        st.caption(
            f"Contribution {m['contributionPerDayEur']:,.0f} EUR per day ({m['marginPercent']:g} % of the "
            "client rate) after contractor rate, expenses and intermediary fee, before overheads."
        )
    if p["readyForApproval"]:
        st.success("Ready for approval: mandatory criteria met and all compliance checks cleared.")
    elif p["openChecks"]:
        st.caption(f"Open compliance checks: {len(p['openChecks'])} of {len(CHECKS)}.")
    delete_button(f"/proposals/{pid}", "proposal", f"del-prop-{pid}")
