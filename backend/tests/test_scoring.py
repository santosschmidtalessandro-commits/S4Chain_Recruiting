import pytest

from app.core.scoring import Criterion, Scorecard


def test_weights_must_total_100() -> None:
    with pytest.raises(ValueError):
        Scorecard((Criterion("a", "A", 50), Criterion("b", "B", 40)), 1, 5)


def test_open_criteria_give_a_range() -> None:
    card = Scorecard((Criterion("a", "A", 60), Criterion("b", "B", 40)), 1, 5)
    points = card.points({"a": 5})
    assert (points.low, points.high, points.open_criteria) == (68.0, 100.0, ("b",))
    assert points.text() == "68 to 100" and not points.complete
    assert card.points({"a": 5, "b": 5}).text() == "100"
