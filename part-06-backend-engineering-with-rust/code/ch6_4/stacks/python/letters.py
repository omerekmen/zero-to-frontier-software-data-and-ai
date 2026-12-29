"""What comes in, and what goes out. Both doors read with the same rules."""

import os
from datetime import date
from typing import Annotated

import office
from fastapi.exceptions import RequestValidationError
from office import Kind, Nothing, Stranger, bookmark
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, ValidationError

LAX = "LAX" in os.environ  # as the libraries come out of the box, to see what happens


def whole(value: object) -> object:
    """For JSON, 3.0 is a whole number. A strict pydantic does not think so."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


Floor = Annotated[int, BeforeValidator(whole), Field(ge=-3, le=40, strict=not LAX)]


class Order(BaseModel):
    """Where shall the courier ring?"""

    model_config = ConfigDict(extra="ignore" if LAX else "forbid", strict=not LAX)
    ring: str = Field(min_length=1, max_length=40, description="The name at the bell")
    floor: Floor | None = Field(None, description="The floor. 0 is the ground floor")

    def of(self) -> office.Order:
        """In the words of the office."""
        return office.Order(self.ring, self.floor)


class Search(BaseModel):
    """Which things do you want to see?"""

    model_config = ConfigDict(extra="ignore" if LAX else "forbid")
    kind: Kind | None = Field(None, description="Only this kind")
    after: str | None = Field(None, json_schema_extra={"format": "ours"})
    limit: int = Field(20, ge=1, le=100, description="How many on one page?")


class Price(BaseModel):
    """In the smallest unit, so 720 are 7.20 euros."""

    amount: int
    currency: str = "EUR"


class Thing(BaseModel):
    """Something that was left in a car."""

    number: str
    kind: str = Field(examples=list(Kind), description="One day, there will be more")
    what: str
    found_on: date
    price: Price

    @classmethod
    def of(cls, item: office.Item) -> Thing:
        """From the words of the office."""
        number, kind, what, found_on, cents = item
        price = Price(amount=cents)
        return cls(
            number=str(number), kind=kind, what=what, found_on=found_on, price=price
        )


class Things(BaseModel):
    """One page of things."""

    things: list[Thing]
    next: str | None
    news: str

    @classmethod
    def of(cls, page: office.Page, search: Search) -> Things:
        """The addresses for the next question belong in the answer."""
        after = f"after={bookmark(page.seen)}"
        kind = f"&kind={search.kind}" if search.kind else ""
        more = f"/v1/things?{after}{kind}&limit={search.limit}"
        return cls(
            things=[Thing.of(item) for item in page.items],
            next=more if page.more else None,
            news=f"/v1/news?{after}",
        )


class Delivery(BaseModel):
    """Something that is going home."""

    thing: str
    state: str = Field(description="First `asked`, and then `on_its_way`")
    price: Price
    ring: str | None
    floor: int | None

    @classmethod
    def of(cls, delivery: office.Delivery) -> Delivery:
        """From the words of the office."""
        number, done, cents, order = delivery
        return cls(
            thing=str(number),
            state="on_its_way" if done else "asked",
            price=Price(amount=cents),
            ring=order.ring if order else None,
            floor=order.floor if order else None,
        )


class FieldProblem(BaseModel):
    """Something is wrong with one field."""

    field: str
    code: str
    problem: str


class Problem(BaseModel):
    """It did not work."""

    type: str
    title: str
    status: int
    errors: list[FieldProblem]


REASONS = {
    400: ("unreadable", "We cannot read your JSON"),
    401: (Stranger.word, Stranger.title),
    404: (Nothing.word, Nothing.title),
    405: ("not-possible", "This is not possible here"),
    415: ("not-json", "Please send JSON, and say so"),
    422: ("question-is-wrong", "Something in your question is wrong"),
}
type Wrong = ValidationError | RequestValidationError

CODES = {
    "missing": "missing",
    "extra_forbidden": "unknown",
    "string_type": "not_text",
    "int_type": "not_whole",
    "int_parsing": "not_whole",
    "string_too_short": "too_short",
    "string_too_long": "too_long",
    "greater_than_equal": "too_low",
    "less_than_equal": "too_high",
    "enum": "not_one_of",
}


def mistakes(why: Wrong) -> list[FieldProblem]:
    """Everything that is wrong, in our own words for programs."""
    return [
        FieldProblem(
            field=str(error["loc"][-1]),
            code=CODES.get(error["type"], error["type"]),
            problem=error["msg"],
        )
        for error in why.errors()
    ]
