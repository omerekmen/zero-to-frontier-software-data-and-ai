"""Reads a paper (OpenAPI 3.1 or 3.2). Is this value as it is written there?"""

from collections.abc import Iterator
from datetime import date
from typing import Any

from houses import Json

METHODS = {"get", "put", "post", "patch", "delete"}


def follow(paper: Json, thing: Json) -> Json:
    """Behind a `$ref` stands the real thing."""
    while "$ref" in thing:
        found: Any = paper
        for name in thing["$ref"].removeprefix("#/").split("/"):
            found = found[name]
        thing = {**found, **{key: x for key, x in thing.items() if key != "$ref"}}
    return thing


def is_a(kind: str, value: object) -> bool:
    """For JSON, 3.0 is a whole number, and `true` is no number at all."""
    match kind:
        case "integer":
            whole = isinstance(value, int) or (
                isinstance(value, float) and value.is_integer()
            )
            return whole and not isinstance(value, bool)
        case "number":
            return isinstance(value, int | float) and not isinstance(value, bool)
    kinds = {"string": str, "boolean": bool, "array": list, "object": dict}
    return value is None if kind == "null" else isinstance(value, kinds[kind])


def is_date(text: str) -> bool:
    """Such as 2026-12-12."""
    try:
        return date.fromisoformat(text).isoformat() == text
    except ValueError:
        return False


def faults(paper: Json, schema: Json, value: Any, at: str = "it") -> Iterator[str]:
    """Everything that is not as it is written on the paper."""
    schema = follow(paper, schema)
    kinds = schema.get("type", [])
    kinds = [kinds] if isinstance(kinds, str) else kinds
    if kinds and not any(is_a(kind, value) for kind in kinds):
        yield f"{at} is no {' or '.join(kinds)}"
        return
    for one in schema.get("allOf", []):
        yield from faults(paper, one, value, at)
    some = schema.get("anyOf") or schema.get("oneOf")
    if some and all(any(faults(paper, one, value, at)) for one in some):
        yield f"{at} is none of the kinds that are allowed"
    if "enum" in schema and value not in schema["enum"]:
        yield f"{at} is none of the words that are allowed"
    match value:
        case str():
            if len(value) < schema.get("minLength", 0):
                yield f"{at} is too short"
            if len(value) > schema.get("maxLength", len(value)):
                yield f"{at} is too long"
            if schema.get("format") == "date" and not is_date(value):
                yield f"{at} is no date"
        case bool() | None:
            pass
        case int() | float():
            if value < schema.get("minimum", value):
                yield f"{at} is too small"
            if value > schema.get("maximum", value):
                yield f"{at} is too large"
        case list():
            for one in value:
                yield from faults(paper, schema.get("items", {}), one, f"{at}[]")
        case dict():
            fields = schema.get("properties", {})
            for name in schema.get("required", []):
                if name not in value:
                    yield f"{at}.{name} is missing"
            for name, one in value.items():
                if name in fields:
                    yield from faults(paper, fields[name], one, f"{at}.{name}")
                elif schema.get("additionalProperties") is False:
                    yield f"{at}.{name} is unknown"


def kinds_of(paper: Json, schema: Json) -> Iterator[Json]:
    """All kinds that may stand in one place."""
    schema = follow(paper, schema)
    parts = schema.get("anyOf", []) + schema.get("oneOf", []) + schema.get("allOf", [])
    yield schema
    for part in parts:
        yield from kinds_of(paper, part)
