"""Bid/no-bid rules: five weighted criteria, blockers and decision thresholds."""
from datetime import datetime

# key: (label, weight)
CRITERIA = {
    "technical_fit": ("Technical fit", 30),
    "references": ("References and eligibility", 25),
    "capacity": ("Resources and availability", 20),
    "commercial": ("Commercial viability", 15),
    "strategic": ("Strategic value", 10),
}
BID = 75
ESCALATE = 60


def deadline_date(text):
    """Deadlines are German local time. A date without a time is open until the end of that day."""
    return datetime.fromisoformat(text if "T" in text else text + "T23:59") if text else None


def assess(tender, review, now):
    scores = {"technical_fit": tender["fit"], **review.get("scores", {})}
    blockers = []
    due = deadline_date(tender["deadline"])
    if review.get("blocker", "").strip():
        blockers.append(review["blocker"].strip())
    if due and due < now:
        blockers.append("Deadline has passed")
    if scores["technical_fit"] == 0:
        blockers.append("No SAP work visible in the notice")

    # A criterion nobody has scored counts 0 for the lowest and 5 for the highest result.
    given = {key: scores.get(key) for key in CRITERIA}
    open_count = sum(value is None for value in given.values())
    low = sum(weight * (given[key] or 0) for key, (_, weight) in CRITERIA.items()) / 5
    high = low + sum(weight for key, (_, weight) in CRITERIA.items() if given[key] is None)

    if blockers:
        label, reason = "No bid", ". ".join(blockers)
    elif high < ESCALATE:
        label, reason = "No bid", f"Cannot reach {ESCALATE} points any more"
    elif low >= BID:
        label, reason = "Consider bid", f"At least {low:g} points"
    elif open_count:
        label, reason = "Needs input", f"{open_count} of {len(CRITERIA)} criteria still open"
    elif low >= ESCALATE:
        label, reason = "Escalate", f"{low:g} points, management decides"
    else:
        label, reason = "No bid", f"{low:g} points, below {ESCALATE}"
    return {"label": label, "reason": reason, "low": low, "high": high, "scores": given}
