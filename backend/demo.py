"""Streamlit page that shows the backend. It uses only the REST API, like the real frontend will.

Start the API first, then: python -m streamlit run demo.py
"""
import os
from datetime import datetime
from typing import get_args

import httpx
import streamlit as st

from models import Stage
from score import CRITERIA, assess

API = os.environ.get("TENDER_API", "http://127.0.0.1:8000")
TEXTS = {"blocker": "Reason that stops a bid", "owner": "Owner", "nextAction": "Next action"}
STAGES = list(get_args(Stage))


def call(method, path, body=None):
    response = httpx.request(method, API + path, json=body, timeout=10)
    response.raise_for_status()
    return response.json()


def points(result):
    low, high = result["low"], result["high"]
    return f"{low:g}" if low == high else f"{low:g} to {high:g}"


def show_list(tenders, results, reviews):
    view = st.radio("Show", ["To review", "No bid", "All"], horizontal=True)
    rows = []
    for t in tenders:
        result = results[t["id"]]
        if view == "All" or (view == "No bid") == (result["label"] == "No bid"):
            rows.append({
                "Title": t["title"], "Buyer": t["buyer"], "Deadline": t["deadline"].replace("T", " ") or "No date",
                "Decision": result["label"], "Points": points(result),
                "Status": reviews.get(t["id"], {}).get("status", STAGES[0]), "Notice": t["url"],
            })
    st.dataframe(rows, hide_index=True, column_config={
        "Title": st.column_config.TextColumn(width=330), "Buyer": st.column_config.TextColumn(width=200),
        "Notice": st.column_config.LinkColumn(display_text="TED")})
    st.caption(f"{len(rows)} of {len(tenders)} tenders")


def show_review(tenders, results, reviews):
    by_id = {t["id"]: t for t in tenders}
    id = st.selectbox("Tender", by_id, format_func=lambda i: f"{by_id[i]['shortName']}: {by_id[i]['title']}")
    tender, result, review = by_id[id], results[id], reviews.get(id, {})

    st.write(f"**{tender['buyer']}**, deadline: {tender['deadline'].replace('T', ' ') or 'none yet'}")
    if tender["description"]:
        st.text(tender["description"])
    st.metric(result["reason"], result["label"], f"{points(result)} points", delta_color="off")

    # Remember what the form showed when it was opened. Only real changes are sent,
    # so entries saved by another user in the meantime are not overwritten.
    form = st.session_state.get("form")
    if not form or form["id"] != id:
        before = {**result["scores"], "status": review.get("status", STAGES[0]),
                  **{key: review.get(key, "") for key in TEXTS}}
        number = st.session_state.get("form_number", 0) + 1
        st.session_state.form_number = number
        form = st.session_state.form = {"id": id, "number": number, "before": before}
    before, number = form["before"], form["number"]

    with st.form(f"review-{number}"):
        after = {}
        options = [None, 0, 1, 2, 3, 4, 5]
        for key, (label, weight) in CRITERIA.items():
            after[key] = st.radio(f"{label}, up to {weight} points", options, options.index(before[key]),
                                  format_func=lambda v: "Not set" if v is None else str(v),
                                  horizontal=True, key=f"{key}-{number}")
        after["status"] = st.selectbox("Status", STAGES, STAGES.index(before["status"]), key=f"status-{number}")
        for key, label in TEXTS.items():
            after[key] = st.text_input(label, before[key], max_chars=2000, key=f"{key}-{number}")
        save = st.form_submit_button("Save", type="primary")

    if save:
        changes = {key: value for key, value in after.items() if value != before[key]}
        scores = {key: changes.pop(key) for key in CRITERIA if key in changes}
        if scores:
            changes["scores"] = scores
        if changes:
            path = f"/api/tenders/{id}/review"
            st.session_state.last = {"id": id, "path": path, "sent": changes, "answer": call("PUT", path, changes)}
            del st.session_state["form"]
            st.rerun()
        st.info("Nothing was changed.")

    last = st.session_state.get("last")
    if last and last["id"] == id:
        st.success("Saved in the database.")
        left, right = st.columns(2)
        left.write(f"Sent: `PUT {last['path']}`")
        left.json(last["sent"])
        right.write("Answer: the full review")
        right.json(last["answer"])


def main():
    st.set_page_config(page_title="SAP tender radar: backend demo", layout="wide")
    st.title("SAP tender radar: backend demo")
    st.caption("Saved TED data from 16 December 2026. This page only shows the backend, it is not the final frontend.")
    try:
        tenders, reviews = call("GET", "/api/tenders"), call("GET", "/api/reviews")
        if not tenders:
            st.warning("The database is empty. Run: python load.py")
            return
        now = datetime.now()
        results = {t["id"]: assess(t, reviews.get(t["id"], {}), now) for t in tenders}
        list_tab, review_tab, api_tab = st.tabs(["Tenders", "Review", "API"])
        with list_tab:
            show_list(tenders, results, reviews)
        with review_tab:
            show_review(tenders, results, reviews)
        with api_tab:
            st.write(f"Try all calls: {API}/docs")
            st.write("`GET /api/reviews`")
            st.json(reviews)
            st.write("`GET /api/tenders`, first of the list")
            st.json(tenders[0])
    except httpx.HTTPStatusError as error:
        st.error(f"The API refused the request: {error.response.status_code} {error.response.text}")
    except httpx.TransportError:
        st.error(f"The API does not answer at {API}. Start it first: python -m uvicorn main:app")


main()
