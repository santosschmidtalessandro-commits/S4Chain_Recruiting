from typing import get_args

import streamlit as st

from app.tenders.schemas import TenderStatus
from app.tenders.scoring import SCORECARD
from demo import api
from demo.ui import pick, ratings, run, save_changes, score_text, selected_row

STATUSES = list(get_args(TenderStatus))
CARD = {
    "criteria": [{"key": c.key, "label": c.label, "weight": c.weight} for c in SCORECARD.criteria],
    "minimum": SCORECARD.minimum,
    "maximum": SCORECARD.maximum,
}


def page() -> None:
    st.title("Tenders")
    c = st.columns([3, 2, 1])
    q = c[0].text_input("Search", placeholder="Title, buyer or description")
    status = c[1].selectbox("Status", [None, *STATUSES], format_func=lambda v: "All" if v is None else v)
    open_only = c[2].toggle("Open only", True)
    data = run(lambda: api.get("/tenders", limit=200, q=q, status=status, openOnly=open_only))
    if not data:
        return
    items = data["items"]
    table = [
        {
            "Title": t["title"],
            "Buyer": t["buyer"],
            "Deadline": t["deadline"].replace("T", " ") or "No date",
            "Decision": t["score"]["label"],
            "Points": score_text(t["score"]),
            "Status": t["assessment"]["status"],
            "Notice": t["url"],
        }
        for t in items
    ]
    event = st.dataframe(
        table,
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key="tender-table",
        column_config={
            "Title": st.column_config.TextColumn(width=340),
            "Buyer": st.column_config.TextColumn(width=200),
            "Notice": st.column_config.LinkColumn(display_text="TED"),
        },
    )
    st.caption(f"{len(items)} of {data['total']} tenders. Select a row to review it.")
    tender = selected_row(event, items)
    if tender:
        st.divider()
        detail(tender)


def detail(t: dict) -> None:
    tid, a, score = t["id"], t["assessment"], t["score"]
    st.subheader(t["title"])
    deadline = t["deadline"].replace("T", " ") or "not set"
    st.caption(f"{t['buyer']} · deadline {deadline} · {t['kind']} · [{tid}]({t['url']})")
    left, right = st.columns([1, 2])
    left.metric(
        "Suggested decision", score["label"], f"{score_text(score)} points", delta_color="off", delta_arrow="off"
    )
    right.info(score["reason"])
    with st.expander("Notice details"):
        st.write(t["description"] or "No description.")
        if t["note"]:
            st.write(t["note"])
        st.write(f"Value: {t['valueEur']:,.0f} EUR" if t["valueEur"] else "Value: not published")
        st.write("Why it matched: " + ", ".join(t["fitReasons"]))

    effective = {**a["scores"]}
    if "technical_fit" not in score["openCriteria"] and effective.get("technicalFit") is None:
        effective["technicalFit"] = t["fit"]
    before = {**a, "scores": effective}
    key = f"tender-{tid}-{st.session_state.get(f'v-{tid}', 0)}"
    with st.form(key):
        rate, other = st.columns(2)
        with rate:
            st.markdown("**Bid/no-bid rating**")
            after = {"scores": ratings(CARD, effective, key)}
        with other:
            st.markdown("**Assessment**")
            after["status"] = pick("Status", STATUSES, a["status"], f"{key}-status")
            after["blocker"] = st.text_area("Reason that stops a bid", a["blocker"], key=f"{key}-blocker")
            after["owner"] = st.text_input("Owner", a["owner"], key=f"{key}-owner")
            after["nextAction"] = st.text_input("Next action", a["nextAction"], key=f"{key}-next")
        if st.form_submit_button("Save", type="primary"):
            save_changes(f"/tenders/{tid}/assessment", before, after, "Assessment saved", f"v-{tid}")
