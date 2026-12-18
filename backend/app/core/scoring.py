"""Weighted scoring shared by all areas: points = sum of weight x rating / maximum rating."""

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Criterion:
    key: str
    label: str
    weight: int


@dataclass(frozen=True, slots=True)
class Points:
    low: float
    high: float
    open_criteria: tuple[str, ...]

    @property
    def complete(self) -> bool:
        return not self.open_criteria

    def text(self) -> str:
        return f"{self.low:g}" if self.low == self.high else f"{self.low:g} to {self.high:g}"


@dataclass(frozen=True, slots=True)
class Scorecard:
    criteria: tuple[Criterion, ...]
    minimum: int
    maximum: int

    def __post_init__(self) -> None:
        if sum(c.weight for c in self.criteria) != 100:
            raise ValueError("Criterion weights must add up to 100.")

    @property
    def keys(self) -> tuple[str, ...]:
        return tuple(c.key for c in self.criteria)

    def points(self, ratings: Mapping[str, int | None]) -> Points:
        """Open criteria give a range: at their minimum for the low end and their maximum for the high end."""
        low = high = 0.0
        missing = []
        for c in self.criteria:
            rating = ratings.get(c.key)
            if rating is None:
                missing.append(c.key)
            low += c.weight * (self.minimum if rating is None else rating) / self.maximum
            high += c.weight * (self.maximum if rating is None else rating) / self.maximum
        return Points(round(low, 1), round(high, 1), tuple(missing))
