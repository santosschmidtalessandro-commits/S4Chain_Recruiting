import streamlit as st

from demo import api
from demo.ui import run

AREAS = {
    None: "All",
    "tender": "Tenders",
    "freelancer": "Freelancers",
    "staffing_request": "Staffing requests",
    "proposal": "Proposals",
    "job": "Jobs",
    "candidate": "Candidates",
    "application": "Applications",
    "privacy": "Deletion runs",
}


def page() -> None:
    st.title("Change log")
    st.write("Every saved change, with the user who made it.")
    area = st.selectbox("Area", list(AREAS), format_func=AREAS.get)
    log = run(lambda: api.get("/audit", limit=200, entity=area))
    if log:
        st.dataframe(
            [
                {
                    "When": e["at"][:16].replace("T", " "),
                    "User": e["username"] or "System",
                    "Area": AREAS.get(e["entity"], e["entity"]),
                    "Record": e["entityId"],
                    "Action": e["action"],
                    "Changed": ", ".join(e["changes"].get("fields", e["changes"].keys())),
                }
                for e in log["items"]
            ],
            hide_index=True,
        )
        st.caption(f"Newest first. {log['total']} entries in total. Times in UTC.")
