from typing import get_args

import streamlit as st

from app.tenders.schemas import Channel, ManualChannel, TenderStatus
from app.tenders.scoring import SCORECARD
from demo import api
from demo.ui import (
    day,
    delete_button,
    number,
    pick,
    ratings,
    run,
    save_changes,
    save_new,
    score_text,
    selected_row,
    tags,
)

STATUSES = list(get_args(TenderStatus))
CHANNELS, MANUAL = list(get_args(Channel)), list(get_args(ManualChannel))
CARD = {
    "criteria": [{"key": c.key, "label": c.label, "weight": c.weight} for c in SCORECARD.criteria],
    "minimum": SCORECARD.minimum,
    "maximum": SCORECARD.maximum,
}


def opportunity_form(before: dict, key: str) -> dict:
    after = {"title": st.text_input("Title", before.get("title", ""), key=f"{key}-title")}
    c = st.columns(3)
    with c[0]:
        after["channel"] = pick("Source", MANUAL, before.get("channel"), f"{key}-channel", optional=True)
    after["platform"] = c[1].text_input("Portal, board or partner", before.get("platform", ""), key=f"{key}-platform")
    after["buyer"] = c[2].text_input("Buyer", before.get("buyer", ""), key=f"{key}-buyer")
    c = st.columns(3)
    with c[0]:
        deadline = day("Deadline", (before.get("deadline") or "")[:10] or None, f"{key}-deadline")
        after["deadline"] = deadline or ""
    with c[1]:
        after["valueEur"] = number("Estimated value (EUR)", before.get("valueEur"), f"{key}-value", 10000.0)
    after["url"] = c[2].text_input("Link", before.get("url") or "", key=f"{key}-url") or None
    after["description"] = st.text_area("Description", before.get("description", ""), key=f"{key}-desc")
    return after


def fetch_from_ted() -> None:
    with st.expander("Fetch new notices from TED"):
        if st.session_state.get("role") != "admin":
            st.caption("Only administrators can start a TED import.")
            return
        st.caption("Asks TED for SAP notices and imports them. Existing assessments are kept.")
        days = st.slider("Published in the last days", 1, 90, 7)
        if st.button("Fetch from TED", type="primary"):
            with st.spinner("Asking TED..."):
                result = run(lambda: api.call("POST", "/tenders/fetch-ted", params={"days": days}, timeout=180))
            if result:
                done = result["imported"]
                st.success(
                    f"{result['received']} notices received, {result['skippedWithoutSap']} without SAP skipped. "
                    f"New: {done['created']}, updated: {done['updated']}, replaced: {done['replaced']}."
                )


def page() -> None:
    st.title("Tenders")
    fetch_from_ted()
    with st.expander("Add an opportunity from another source"):
        st.caption("For supplier portals, project boards, partners or direct requests. TED notices come by import.")
        key = f"new-opp-{st.session_state.get('v-new-opp', 0)}"
        with st.form(key):
            body = opportunity_form({}, key)
            if st.form_submit_button("Add opportunity", type="primary"):
                save_new("/tenders", body, "Opportunity added", "v-new-opp", {"title": "Title", "channel": "Source"})
    c = st.columns([3, 2, 2, 1, 1])
    q = c[0].text_input("Search", placeholder="Title, buyer or description")
    status = c[1].selectbox("Status", [None, *STATUSES], format_func=lambda v: "All" if v is None else v)
    channel = c[2].selectbox("Source", [None, *CHANNELS], format_func=lambda v: "All" if v is None else v)
    open_only = c[3].toggle("Open only", True)
    favourites = c[4].toggle("Favourites")
    data = run(
        lambda: api.get(
            "/tenders",
            limit=200,
            q=q,
            status=status,
            channel=channel,
            openOnly=open_only,
            favourite=True if favourites else None,
        )
    )
    if not data:
        return
    items = data["items"]
    table = [
        {
            "Title": t["title"],
            "Buyer": t["buyer"],
            "Source": t["channel"],
            "Deadline": t["deadline"].replace("T", " ") or "No date",
            "Decision": t["score"]["label"],
            "Points": score_text(t["score"]),
            "Status": t["assessment"]["status"],
            "★": "★" if t["assessment"]["favourite"] else "",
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
            "Notice": st.column_config.LinkColumn(display_text="Open"),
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
    link = f"[{tid}]({t['url']})" if t["url"] else tid
    st.caption(f"{t['buyer']} · deadline {deadline} · {t['channel']} · {link}")
    if t["channel"] != "TED":
        with st.expander("Edit opportunity"):
            key = f"opp-{tid}-{st.session_state.get(f'v-opp-{tid}', 0)}"
            with st.form(key):
                after = opportunity_form(t, key)
                if st.form_submit_button("Save", type="primary"):
                    save_changes(f"/tenders/{tid}", t, after, "Opportunity saved", f"v-opp-{tid}")
            delete_button(f"/tenders/{tid}", "opportunity", f"del-opp-{tid}")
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
        rate, register = st.columns(2)
        with rate:
            st.markdown("**Bid/no-bid rating**")
            after = {"scores": ratings(CARD, effective, key)}
            after["blocker"] = st.text_area("Reason that stops a bid", a["blocker"], key=f"{key}-blocker")
            after["mandatoryCriteriaMet"] = pick(
                "Mandatory criteria met", [True, False], a["mandatoryCriteriaMet"], f"{key}-mand", optional=True
            )
        with register:
            st.markdown("**Opportunity register**")
            after["status"] = pick("Status", [a["status"], *a["nextStatuses"]], a["status"], f"{key}-status")
            after["favourite"] = st.checkbox("Favourite", a["favourite"], key=f"{key}-fav")
            after["owner"] = st.text_input("Owner", a["owner"], key=f"{key}-owner")
            after["nextAction"] = st.text_input("Next action", a["nextAction"], key=f"{key}-next")
            after["followUpOn"] = day("Follow up on", a["followUpOn"], f"{key}-follow")
            after["sapModules"] = tags("SAP modules", a["sapModules"], f"{key}-modules")
            after["lot"] = st.text_input("Lot", a["lot"], key=f"{key}-lot")
            after["contact"] = st.text_input("Contact", a["contact"], key=f"{key}-contact")
            after["eligibility"] = st.text_input("Eligibility", a["eligibility"], key=f"{key}-elig")
            c = st.columns(3)
            with c[0]:
                after["availableConsultants"] = st.number_input(
                    "Consultants available", 0, 1000, a["availableConsultants"], key=f"{key}-cons", placeholder="–"
                )
            with c[1]:
                after["revenuePotentialEur"] = number(
                    "Revenue potential (EUR)", a["revenuePotentialEur"], f"{key}-rev", 10000.0
                )
            with c[2]:
                after["marginPercent"] = st.number_input(
                    "Margin (%)", -100.0, 100.0, a["marginPercent"], key=f"{key}-margin", placeholder="–"
                )
        if st.form_submit_button("Save", type="primary"):
            save_changes(f"/tenders/{tid}/assessment", before, after, "Assessment saved", f"v-{tid}")

    requests = run(lambda: api.get("/staffing-requests", tenderId=tid))
    if requests and requests["items"]:
        st.markdown("**Staffing requests for this tender**")
        st.dataframe(
            [
                {"Request": r["title"], "Status": r["status"], "Proposals": r["proposalCount"]}
                for r in requests["items"]
            ],
            hide_index=True,
        )
