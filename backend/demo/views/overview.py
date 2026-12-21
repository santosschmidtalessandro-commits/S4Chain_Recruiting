import streamlit as st

from demo import api
from demo.ui import run


def page() -> None:
    st.title("Overview")
    data = run(lambda: api.get("/overview"))
    if not data:
        return
    t, f, r = data["tenders"], data["freelancers"], data["recruiting"]

    st.subheader("Tenders")
    c = st.columns(4)
    c[0].metric("Open tenders", t["open"], help=f"{t['total']} stored, including those whose deadline has passed")
    c[1].metric("Consider bid", t["decisions"].get("Consider bid", 0))
    c[2].metric("Needs input", t["decisions"].get("Needs input", 0))
    c[3].metric("Favourites", t["favourites"])

    st.subheader("Freelancers")
    c = st.columns(4)
    c[0].metric("Active in pool", f["pool"])
    c[1].metric("Open staffing requests", f["openRequests"])
    c[2].metric("Priority proposals (80+)", f["priorityProposals"])
    c[3].metric("Ready for approval", f["readyForApproval"])
    if f["availabilityStale"]:
        st.caption(f"{f['availabilityStale']} active freelancers need their availability checked again.")

    st.subheader("Recruiting")
    c = st.columns(4)
    c[0].metric("Open jobs", r["openJobs"])
    c[1].metric("Candidates in process", r["activeApplications"])
    c[2].metric("Talent pool", r["talentPool"])

    overdue = f["deletionOverdue"] + r["deletionOverdue"]
    if overdue:
        st.error(f"{overdue} people are past their deletion date. See Data protection.")
