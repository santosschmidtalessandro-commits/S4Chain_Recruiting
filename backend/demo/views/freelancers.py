from typing import get_args

import streamlit as st

from app.core.personal import LegalBasis
from app.freelancers.schemas import ContractModel, PoolStatus, ProfileType, WorkMode
from demo import api
from demo.ui import day, delete_button, number, pick, privacy_fields, run, save_changes, save_new, selected_row, tags

PROFILES, POOL, WORK = list(get_args(ProfileType)), list(get_args(PoolStatus)), list(get_args(WorkMode))
CONTRACTS, BASES = list(get_args(ContractModel)), list(get_args(LegalBasis))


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


def page() -> None:
    st.title("Freelancers")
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

    c = st.columns([3, 2, 2, 2])
    q = c[0].text_input("Search", placeholder="Name, location or skill", key="fl-q")
    profile = c[1].selectbox("Profile", [None, *PROFILES], format_func=lambda v: v or "All", key="fl-profile")
    module = c[2].text_input("SAP module", key="fl-module")
    status = c[3].selectbox("Pool status", [None, *POOL], format_func=lambda v: v or "All", key="fl-status")
    data = run(
        lambda: api.get("/freelancers", limit=200, q=q, profileType=profile, sapModule=module, poolStatus=status)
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
    delete_button(f"/freelancers/{fid}", "freelancer", f"del-fl-{fid}")
