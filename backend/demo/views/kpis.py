import streamlit as st

from demo import api
from demo.ui import run


def _value(value: float | None, unit: str = "") -> str:
    return "–" if value is None else f"{value:g}{unit}"


def _row(items: list[tuple[str, object, str | None]]) -> None:
    for column, (label, value, target) in zip(st.columns(len(items)), items, strict=True):
        column.metric(label, value, help=f"Target: {target}" if target else None)


def page() -> None:
    st.title("KPIs")
    days = st.segmented_control("Period", [30, 90, 365], default=30, format_func=lambda d: f"Last {d} days")
    data = run(lambda: api.get("/kpis", days=days or 30))
    if not data:
        return
    st.caption(
        f"Since {data['since']}. Targets from the concept documents are shown on hover; they are planning values."
    )

    a = data["acquisition"]
    t = a["targets"]
    st.subheader("Project acquisition")
    _row(
        [
            ("New opportunities", a["newOpportunities"], t["newOpportunities"]),
            ("Qualified", a["qualified"], t["qualified"]),
            ("Bids submitted", a["bidsSubmitted"], t["bidsSubmitted"]),
            ("Won / lost / no bid", f"{a['won']} / {a['lost']} / {a['noBid']}", None),
        ]
    )
    _row(
        [
            ("Win rate, all time", _value(a["winRatePercent"], " %"), None),
            ("Open pipeline (EUR)", f"{a['openPipelineValueEur']:,.0f}", None),
        ]
    )
    if a["newByChannel"]:
        st.caption("New by source: " + ", ".join(f"{k} {v}" for k, v in a["newByChannel"].items()))

    f = data["freelancers"]
    t = f["targets"]
    st.subheader("Freelancer sourcing")
    _row(
        [
            ("New requests", f["newRequests"], None),
            ("Proposals per open request", _value(f["proposalsPerOpenRequest"]), t["proposalsPerOpenRequest"]),
            ("Days to first proposal", _value(f["shortlistDays"]), t["shortlistDays"]),
            ("Average margin", _value(f["averageMarginPercent"], " %"), None),
        ]
    )
    if f["availabilityToCheck"]:
        st.caption(
            f"{f['availabilityToCheck']} active freelancers need their availability checked "
            f"({t['availabilityToCheck']})."
        )

    r = data["recruiting"]
    t = r["targets"]
    st.subheader("Recruiting")
    _row(
        [
            ("Identified", r["identified"], t["identified"]),
            ("Contacted", r["contacted"], t["contacted"]),
            ("Response rate", _value(r["responseRatePercent"], " %"), t["responseRate"]),
            ("Initial interviews", r["initialInterviews"], t["initialInterviews"]),
        ]
    )
    _row(
        [
            ("Technical interviews", r["technicalInterviews"], t["technicalInterviews"]),
            ("Offers", r["offers"], t["offers"]),
            ("Hires", r["hires"], t["hires"]),
            ("Time to hire (days)", _value(r["timeToHireDays"]), t["timeToHire"]),
        ]
    )
