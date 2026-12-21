import streamlit as st

from demo import api
from demo.ui import run


def page() -> None:
    st.title("Data protection")
    st.write(
        "Every freelancer and candidate has a deletion date. People past that date are deleted together with their "
        "proposals and applications. The change log keeps only the names of changed fields for people, never values."
    )
    within = st.slider("Show deletion dates within the next days", 0, 180, 30)
    due = run(lambda: api.get("/privacy/due", withinDays=within))
    if due:
        st.dataframe(
            [
                {
                    "Type": d["type"].title(),
                    "Name": d["name"],
                    "Delete by": d["retentionUntil"],
                    "Overdue": "Yes" if d["overdue"] else "",
                }
                for d in due
            ],
            hide_index=True,
        )
        st.caption("To keep someone longer, change their deletion date on the Freelancers or Recruiting page.")
    elif due is not None:
        st.success("No deletion dates in this period.")

    if st.session_state.get("role") != "admin":
        st.caption("Only administrators can delete overdue records.")
        return
    with st.popover("Delete overdue records"):
        st.write(
            "Permanently deletes every person whose deletion date has passed, with their proposals and applications."
        )
        if st.button("Delete now", type="primary"):
            result = run(lambda: api.post("/privacy/purge"))
            if result:
                st.success(f"Deleted {result['freelancers']} freelancers and {result['candidates']} candidates.")
