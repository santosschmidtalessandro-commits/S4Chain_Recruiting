from typing import get_args

import streamlit as st

from app.core.personal import LegalBasis
from app.freelancers.schemas import WorkMode
from app.recruiting.schemas import Interest, JobStatus, RoleLevel, Seniority, Stage
from app.recruiting.scoring import SCORECARD
from demo import api
from demo.ui import (
    day,
    delete_button,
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

ROLES, LEVELS, INTEREST = list(get_args(RoleLevel)), list(get_args(Seniority)), list(get_args(Interest))
JOB_STATES, STAGES, WORK, BASES = (
    list(get_args(JobStatus)),
    list(get_args(Stage)),
    list(get_args(WorkMode)),
    list(get_args(LegalBasis)),
)
CARD = {
    "criteria": [{"key": c.key, "label": c.label, "weight": c.weight} for c in SCORECARD.criteria],
    "minimum": SCORECARD.minimum,
    "maximum": SCORECARD.maximum,
}


def page() -> None:
    st.title("Recruiting")
    jobs, candidates = st.tabs(["Jobs", "Candidates"])
    with jobs:
        jobs_tab()
    with candidates:
        candidates_tab()


# Jobs


def job_form(before: dict, key: str) -> dict:
    c = st.columns(2)
    after = {"title": c[0].text_input("Title", before.get("title", ""), key=f"{key}-title")}
    with c[1]:
        after["roleLevel"] = pick("Role", ROLES, before.get("roleLevel"), f"{key}-role", optional=True)
    c = st.columns(4)
    with c[0]:
        after["focusAreas"] = tags("Focus areas", before.get("focusAreas", []), f"{key}-focus")
    after["location"] = c[1].text_input("Location", before.get("location", ""), key=f"{key}-loc")
    with c[2]:
        after["workMode"] = pick("Work mode", WORK, before.get("workMode"), f"{key}-mode", optional=True)
    with c[3]:
        after["headcount"] = st.number_input("Headcount", 1, 100, before.get("headcount", 1), key=f"{key}-head")
    after["description"] = st.text_area("Description", before.get("description", ""), key=f"{key}-desc")
    after["mandatoryRequirements"] = st.text_area(
        "Mandatory requirements", before.get("mandatoryRequirements", ""), key=f"{key}-mand"
    )
    c = st.columns(3)
    with c[0]:
        after["status"] = pick("Status", JOB_STATES, before.get("status", "Open"), f"{key}-status")
    after["owner"] = c[1].text_input("Owner", before.get("owner", ""), key=f"{key}-owner")
    after["nextAction"] = c[2].text_input("Next action", before.get("nextAction", ""), key=f"{key}-next")
    return after


def jobs_tab() -> None:
    with st.expander("New job"):
        key = f"new-job-{st.session_state.get('v-new-job', 0)}"
        with st.form(key):
            body = job_form({}, key)
            if st.form_submit_button("Create job", type="primary"):
                save_new("/jobs", body, "Job created", "v-new-job", {"title": "Title", "roleLevel": "Role"})
    status = st.selectbox("Status", [None, *JOB_STATES], 1, format_func=lambda v: v or "All", key="job-status")
    data = run(lambda: api.get("/jobs", limit=200, status=status))
    if not data:
        return
    items = data["items"]
    event = st.dataframe(
        [
            {
                "Job": j["title"],
                "Role": j["roleLevel"],
                "Focus": ", ".join(j["focusAreas"]),
                "Status": j["status"],
                "Candidates": j["applicationCount"],
            }
            for j in items
        ],
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key="job-table",
    )
    selected = selected_row(event, items)
    if not selected:
        st.caption("Select a job to see and rate its candidates.")
        return
    job_detail(selected["id"])


def job_detail(jid: int) -> None:
    job = run(lambda: api.get(f"/jobs/{jid}"))
    if not job:
        return
    st.subheader(job["title"])
    with st.expander("Edit job"):
        key = f"job-{jid}-{st.session_state.get(f'v-job-{jid}', 0)}"
        with st.form(key):
            after = job_form(job, key)
            if st.form_submit_button("Save", type="primary"):
                save_changes(f"/jobs/{jid}", job, after, "Job saved", f"v-job-{jid}")
        delete_button(f"/jobs/{jid}", "job", f"del-job-{jid}")

    st.markdown("**Candidates, best score first**")
    apps = job["applications"]
    event = st.dataframe(
        [
            {
                "Candidate": a["candidate"]["name"],
                "Seniority": a["candidate"]["seniority"],
                "Points": score_text(a["score"]),
                "Assessment": a["score"]["label"],
                "Stage": a["stage"],
            }
            for a in apps
        ],
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key=f"app-table-{jid}",
    )
    people = run(lambda: api.get("/candidates", limit=200)) or {"items": []}
    taken = {a["candidate"]["id"] for a in apps}
    choices = {c["id"]: c["name"] for c in people["items"] if c["id"] not in taken}
    c = st.columns([3, 1])
    pick_id = c[0].selectbox(
        "Add a candidate",
        [None, *choices],
        format_func=lambda v: choices.get(v, "–"),
        key=f"add-app-{jid}-{st.session_state.get(f'v-job-{jid}', 0)}",
    )
    if c[1].button("Add", disabled=pick_id is None, key=f"add-app-btn-{jid}"):
        save_new(f"/jobs/{jid}/applications", {"candidateId": pick_id}, "Candidate added", f"v-job-{jid}")
    selected = selected_row(event, apps)
    if selected:
        application_form(selected)


def application_form(a: dict) -> None:
    aid = a["id"]
    st.markdown(f"**Assess {a['candidate']['name']}**: {a['score']['label']}, {score_text(a['score'])} points.")
    key = f"app-{aid}-{st.session_state.get(f'v-app-{aid}', 0)}"
    with st.form(key):
        left, right = st.columns(2)
        with left:
            after = {"scores": ratings(CARD, a["scores"], key)}
        with right:
            after["stage"] = pick("Stage", STAGES, a["stage"], f"{key}-stage")
            after["mandatoryRequirementsMet"] = pick(
                "Mandatory requirements met", [True, False], a["mandatoryRequirementsMet"], f"{key}-mand", optional=True
            )
            after["owner"] = st.text_input("Owner", a["owner"], key=f"{key}-owner")
            after["nextAction"] = st.text_input("Next action", a["nextAction"], key=f"{key}-next")
            after["notes"] = st.text_area("Notes", a["notes"], key=f"{key}-notes")
        if st.form_submit_button("Save assessment", type="primary"):
            save_changes(f"/applications/{aid}", a, after, "Assessment saved", f"v-app-{aid}")
    delete_button(f"/applications/{aid}", "application", f"del-app-{aid}")


# Candidates


def candidate_form(before: dict, key: str) -> dict:
    c = st.columns(3)
    after = {
        "name": c[0].text_input("Name", before.get("name", ""), key=f"{key}-name"),
        "email": c[1].text_input("Email", before.get("email") or "", key=f"{key}-email") or None,
        "phone": c[2].text_input("Phone", before.get("phone") or "", key=f"{key}-phone") or None,
    }
    c = st.columns(3)
    with c[0]:
        after["roleInterest"] = pick(
            "Role of interest", ROLES, before.get("roleInterest"), f"{key}-role", optional=True
        )
    with c[1]:
        after["seniority"] = pick("Seniority", LEVELS, before.get("seniority"), f"{key}-level", optional=True)
    with c[2]:
        after["yearsExperience"] = st.number_input(
            "Years of experience", 0, 60, before.get("yearsExperience"), key=f"{key}-years", placeholder="–"
        )
    c = st.columns(3)
    with c[0]:
        after["expertise"] = tags("Expertise", before.get("expertise", []), f"{key}-exp")
    with c[1]:
        after["languages"] = tags("Languages", before.get("languages", []), f"{key}-lang")
    after["profileUrl"] = c[2].text_input("Profile link", before.get("profileUrl") or "", key=f"{key}-url") or None
    c = st.columns(4)
    after["source"] = c[0].text_input("Source", before.get("source", ""), key=f"{key}-source")
    after["location"] = c[1].text_input("Location", before.get("location", ""), key=f"{key}-loc")
    after["availability"] = c[2].text_input("Availability", before.get("availability", ""), key=f"{key}-avail")
    with c[3]:
        after["salaryExpectationEur"] = st.number_input(
            "Salary expectation (EUR)",
            0,
            1_000_000,
            before.get("salaryExpectationEur"),
            step=5000,
            key=f"{key}-salary",
            placeholder="Only if volunteered",
        )
    after["qualifications"] = st.text_area("Qualifications", before.get("qualifications", ""), key=f"{key}-qual")
    c = st.columns(4)
    with c[0]:
        after["interest"] = pick("Interest", INTEREST, before.get("interest", "Unknown"), f"{key}-interest")
    with c[1]:
        after["lastContactOn"] = day("Last contact", before.get("lastContactOn"), f"{key}-contact")
    after["owner"] = c[2].text_input("Owner", before.get("owner", ""), key=f"{key}-owner")
    with c[3]:
        st.write("")
        after["talentPool"] = st.checkbox("Talent pool", before.get("talentPool", False), key=f"{key}-pool")
    after["nextAction"] = st.text_input("Next action", before.get("nextAction", ""), key=f"{key}-next")
    after.update(privacy_fields(before, key, BASES))
    return after


def candidates_tab() -> None:
    with st.expander("Add a candidate"):
        key = f"new-cand-{st.session_state.get('v-new-cand', 0)}"
        with st.form(key):
            body = candidate_form({}, key)
            if st.form_submit_button("Add candidate", type="primary"):
                save_new(
                    "/candidates",
                    body,
                    "Candidate added",
                    "v-new-cand",
                    {"name": "Name", "legalBasis": "Legal basis"},
                )
    c = st.columns([3, 2, 1])
    q = c[0].text_input("Search", placeholder="Name, location or expertise", key="cand-q")
    role = c[1].selectbox("Role of interest", [None, *ROLES], format_func=lambda v: v or "All", key="cand-role")
    pool_only = c[2].toggle("Talent pool", key="cand-pool")
    data = run(
        lambda: api.get("/candidates", limit=200, q=q, roleInterest=role, talentPool=True if pool_only else None)
    )
    if not data:
        return
    items = data["items"]
    event = st.dataframe(
        [
            {
                "Name": x["name"],
                "Role of interest": x["roleInterest"],
                "Seniority": x["seniority"],
                "Expertise": ", ".join(x["expertise"]),
                "Talent pool": "Yes" if x["talentPool"] else "",
                "Delete by": x["retentionUntil"],
            }
            for x in items
        ],
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key="cand-table",
    )
    st.caption(f"{data['total']} candidates. Select a row to edit.")
    selected = selected_row(event, items)
    if not selected:
        return
    cid = selected["id"]
    st.subheader(selected["name"])
    key = f"cand-{cid}-{st.session_state.get(f'v-cand-{cid}', 0)}"
    with st.form(key):
        after = candidate_form(selected, key)
        if st.form_submit_button("Save", type="primary"):
            save_changes(f"/candidates/{cid}", selected, after, "Candidate saved", f"v-cand-{cid}")
    apps = run(lambda: api.get(f"/candidates/{cid}/applications"))
    if apps:
        st.markdown("**Applications**")
        st.dataframe(
            [{"Job": a["job"]["title"], "Stage": a["stage"], "Points": score_text(a["score"])} for a in apps],
            hide_index=True,
        )
    delete_button(f"/candidates/{cid}", "candidate", f"del-cand-{cid}")
