"""A guard for promises. It compares two descriptions of the same door (OpenAPI 3), old and new.

  +  there is more than before: nobody has to do anything
  ?  something new in an old place: only for readers who can bear it
  !  somebody has to change his program

Usage: python3.15 compat.py old.json new.json
"""

import json
import re
import sys
from pathlib import Path
from typing import Any, Literal, NamedTuple

type Json = dict[str, Any]
type Mark = Literal["+", "?", "!"]
type Side = Literal["question", "answer"]

METHODS = {"get", "post", "put", "patch", "delete", "query"}


class Note(NamedTuple):
    mark: Mark
    where: str
    text: str


class Kind(NamedTuple):
    """One kind of thing that may stand in a place, for example an object with the name Ride."""

    name: str
    kind: str
    schema: Json

    @property
    def word(self) -> str:
        return self.name or self.kind


def follow(api: Json, thing: Json) -> tuple[str, Json]:
    """Behind a `$ref` stands the real thing. Its name is the last part of the address."""
    name = ""
    while "$ref" in thing:
        *_, group, name = thing["$ref"].split("/")
        thing = api["components"][group][name]
    return name, thing


def operations(api: Json) -> dict[str, Json]:
    """`GET /rides/{number}` and `GET /rides/{id}` are the same door."""
    return {
        f"{method.upper()} {re.sub(r'{.*?}', '{}', path)}": {
            **operation,
            "parameters": item.get("parameters", []) + operation.get("parameters", []),
        }
        for path, item in api["paths"].items()
        for method, operation in item.items()
        if method in METHODS
    }


def body(api: Json, holder: Json | None) -> Json:
    """The schema of the first kind of content. Usually, there is only one."""
    content = follow(api, holder or {})[1].get("content", {})
    return next((kind.get("schema", {}) for kind in content.values()), {})


def question(api: Json, operation: Json) -> Json:
    """Address and headers of a question, as one object."""
    parts = [follow(api, part)[1] for part in operation["parameters"]]
    return {
        "type": "object",
        "properties": {part["name"]: part.get("schema", {}) for part in parts},
        "required": [part["name"] for part in parts if part.get("required")],
    }


def merged(api: Json, schema: Json) -> Json:
    """`allOf`: an object with everything that its parts have."""
    parts = [follow(api, part)[1] for part in schema["allOf"]] + [schema]
    fields = {key: x for part in parts for key, x in part.get("properties", {}).items()}
    must = [name for part in parts for name in part.get("required", [])]
    return {"type": "object", "properties": fields, "required": must}


def kinds(api: Json, schema: Json) -> dict[str, Kind]:
    """Everything that may stand here, by its name, or by its type if it has no name."""
    name, schema = follow(api, schema)
    if several := schema.get("anyOf") or schema.get("oneOf"):
        found = {key: kind for one in several for key, kind in kinds(api, one).items()}
    else:
        schema = merged(api, schema) if "allOf" in schema else schema
        types = schema.get("type") or ("object" if "properties" in schema else "any")
        found = {
            (name if name and one != "null" else one): Kind(name, one, schema)
            for one in ([types] if isinstance(types, str) else types)
        }
    if schema.get("nullable"):  # this is how OpenAPI 3.0 says it
        found["null"] = Kind("", "null", {})
    return found


class Guard:
    def __init__(self, old: Json, new: Json) -> None:
        self.old, self.new = old, new
        self.notes: set[Note] = set()
        self.seen: set[tuple[str, str, Side]] = set()

    def note(self, mark: Mark, where: str, text: str) -> None:
        self.notes.add(Note(mark, where, text))

    def look(self) -> list[Note]:
        before, after = operations(self.old), operations(self.new)
        for door in after.keys() - before.keys():
            self.note("+", door, "this door is new")
        for door in before.keys() - after.keys():
            self.note("!", door, "this door is gone")
        for door in sorted(before.keys() & after.keys()):
            self.door(door, before[door], after[door])
        return sorted(self.notes, key=lambda note: (note.where, note.text))

    def door(self, door: str, old: Json, new: Json) -> None:
        asked = question(self.old, old), question(self.new, new)
        self.fields(*asked, "question", door)
        if "requestBody" in old and "requestBody" in new:
            bodies = (
                body(self.old, old["requestBody"]),
                body(self.new, new["requestBody"]),
            )
            self.compare(*bodies, "question", f"{door} body")
        good, good_now = (
            {status for status in one["responses"] if status.startswith("2")}
            for one in (old, new)
        )
        for status in good - good_now:
            self.note("!", door, f"the answer {status} is gone")
        for status in sorted(good & good_now):
            answers = (
                body(self.old, old["responses"][status]),
                body(self.new, new["responses"][status]),
            )
            self.compare(*answers, "answer", f"{door} {status}")

    def compare(self, old: Json, new: Json, side: Side, where: str) -> None:
        """Whoever asks may be allowed more than before. Whoever answers may not."""
        before, after = kinds(self.old, old), kinds(self.new, new)
        if "any" in before or "any" in after:
            return  # nobody has promised anything
        pairs = [(before[key], after[key]) for key in before if key in after]
        gone = [before[key] for key in before.keys() - after.keys()]
        came = [after[key] for key in after.keys() - before.keys()]
        if len(gone) == len(came) == 1 and gone[0].kind == came[0].kind:
            pairs.append((gone.pop(), came.pop()))  # it only has another name
        if side == "question":
            for kind in gone:
                self.note("!", where, f"it does not take {kind.word} any more")
            for kind in came:
                self.note("+", where, f"it also takes {kind.word}")
        for kind in came if side == "answer" else []:
            if gone or kind.word == "null":
                self.note("!", where, f"suddenly, it can be {kind.word}")
            else:
                self.note("?", where, f"it can also be {kind.word} now")
        for one, other in pairs:
            names = (one.name, other.name, side)
            if any(names[:2]) and names in self.seen:
                continue  # we know this pair already
            self.seen.add(names)
            place = one.name if one.name == other.name else ""
            self.fields(one.schema, other.schema, side, place or where)

    def fields(self, old: Json, new: Json, side: Side, where: str) -> None:
        self.values(old.get("enum"), new.get("enum"), side, where)
        if "items" in old and "items" in new:
            self.compare(old["items"], new["items"], side, f"{where}[]")
        before, after = old.get("properties", {}), new.get("properties", {})
        must, must_now = set(old.get("required", [])), set(new.get("required", []))
        for name in before.keys() - after.keys():
            self.note("!", f"{where}.{name}", "this field is gone")
        for name in after.keys() - before.keys():
            if side == "question" and name in must_now:
                self.note("!", f"{where}.{name}", "this field is new, and necessary")
            else:
                self.note("+", f"{where}.{name}", "this field is new")
        for name in sorted(before.keys() & after.keys()):
            if side == "question" and name in must_now - must:
                self.note("!", f"{where}.{name}", "this field is necessary now")
            if side == "answer" and name in must - must_now:
                self.note("!", f"{where}.{name}", "this field can be missing now")
            self.compare(before[name], after[name], side, f"{where}.{name}")

    def values(self, old: Any, new: Any, side: Side, where: str) -> None:
        before, after = set(map(str, old or [])), set(map(str, new or []))
        if side == "question" and after:
            for value in before - after:
                self.note("!", where, f"the value {value} is gone")
            if not before:
                self.note("!", where, "only some values are allowed now")
        for value in after - before if before else set():
            self.note(
                "+" if side == "question" else "?", where, f"the value {value} is new"
            )


def main(old: str, new: str) -> None:
    apis = [json.loads(Path(name).read_text()) for name in (old, new)]
    for note in Guard(*apis).look():
        print(f"{note.mark} {note.where}: {note.text}")


if __name__ == "__main__":
    main(*sys.argv[1:])
