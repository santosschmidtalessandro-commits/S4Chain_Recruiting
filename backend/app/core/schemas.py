"""Shared schema base, partial-update helper and paging."""

import copy
from decimal import Decimal
from typing import Annotated, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, StringConstraints, create_model
from pydantic.alias_generators import to_camel

T = TypeVar("T")

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=5000)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Email = Annotated[str, StringConstraints(strip_whitespace=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")]
Url = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000, pattern=r"^https?://\S+$")]
Tags = Annotated[
    list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]], Field(max_length=50)
]
# Money is calculated exactly as Decimal with at most two decimal places (cents). In JSON it stays a number.
AsJsonNumber = PlainSerializer(float, return_type=float, when_used="json")
Money = Annotated[Decimal, Field(ge=0, le=100_000_000, max_digits=11, decimal_places=2), AsJsonNumber]
Amount = Annotated[Decimal, AsJsonNumber]
"""A calculated amount in euros, which may be negative (for example a contribution)."""


class Schema(BaseModel):
    """API models use camelCase on the wire and snake_case in Python."""

    model_config = ConfigDict(
        alias_generator=to_camel, validate_by_name=True, validate_by_alias=True, from_attributes=True, extra="forbid"
    )


class VersionCheck(Schema):
    """Optional on every change: the `version` the client loaded. A record changed since then answers 409."""

    version: (
        Annotated[int, Field(ge=0, description="Version you loaded; leave out to save without the check")] | None
    ) = None


S = TypeVar("S", bound=BaseModel)


def partial(model: type[S], name: str) -> type[S]:
    """A copy of `model` where every field may be left out.

    A field that is left out stays unchanged. Sending null is only accepted where the field itself allows null,
    so required values cannot be cleared by accident.
    """
    fields = {}
    for field_name, info in model.model_fields.items():
        optional = copy.copy(info)
        optional.default = None
        optional.default_factory = None
        fields[field_name] = (info.annotation, optional)
    return create_model(name, __base__=Schema, **fields)  # type: ignore[call-overload]


class Page(Schema, Generic[T]):
    items: list[T]
    total: int
    limit: int
    offset: int


class ScoreOut(Schema):
    low: float = Field(description="Lowest possible points with the open criteria at their minimum")
    high: float = Field(description="Highest possible points with the open criteria at their maximum")
    open_criteria: list[str]
    label: str
    reason: str
