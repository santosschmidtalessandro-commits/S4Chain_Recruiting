import json
import sys
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from score import CRITERIA, assess

SAMPLE = json.loads((ROOT / "data" / "tenders.json").read_text(encoding="utf-8"))
NOW = datetime(2026, 12, 16, 8, 30)


def label(now=NOW, deadline="2027-01-04", blocker="", **scores):
    return assess({**SAMPLE[0], "deadline": deadline}, {"scores": scores, "blocker": blocker}, now)["label"]


def every(value):
    return dict.fromkeys(CRITERIA, value)


def test_limits():
    assert sum(weight for _, weight in CRITERIA.values()) == 100
    assert label(**every(2)) == "No bid"
    assert label(**every(3)) == "Escalate"  # exactly 60
    assert label(**{**every(4), "references": 3}) == "Consider bid"  # exactly 75


def test_missing_points_give_a_range():
    result = assess(SAMPLE[0], {}, NOW)
    assert (result["label"], result["low"], result["high"]) == ("Needs input", 30, 100)


def test_a_blocker_wins():
    assert label(**every(5), blocker="Reference is missing") == "No bid"


def test_10_of_20_need_a_review():
    assert sum(assess(t, {}, NOW)["label"] != "No bid" for t in SAMPLE) == 10


@pytest.mark.parametrize("now, expected", [
    (datetime(2027, 1, 4, 18), "Needs input"), (datetime(2027, 1, 5, 0, 30), "No bid")])
def test_deadline_without_time_is_open_until_the_evening(now, expected):
    assert label(now=now) == expected
