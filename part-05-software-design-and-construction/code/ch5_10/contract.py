"""Does the door keep its description? We ask, and compare every answer with `openapi.json`."""

import json
import re
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from compat import METHODS, Json, body, follow
from door.rides import Door
from door.web import Answer, Question

API: Json = json.loads(Path(__file__).with_name("openapi.json").read_text())
KINDS = {
    "object": dict,
    "array": list,
    "string": str,
    "integer": int,
    "null": type(None),
}


def faults(api: Json, schema: Json, value: Any, where: str) -> Iterator[str]:
    """Everything that is not as it is written in the description."""
    _, schema = follow(api, schema)
    kinds = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
    if not any(isinstance(value, KINDS[kind]) for kind in kinds):
        yield f"{where}: {value!r} is not {' or '.join(kinds)}"
    elif "enum" in schema and value not in schema["enum"]:
        yield f"{where}: nobody has heard of {value!r}"
    elif isinstance(value, list):
        for number, one in enumerate(value):
            yield from faults(api, schema["items"], one, f"{where}[{number}]")
    elif isinstance(value, dict):
        for name in set(schema["required"]) - value.keys():
            yield f"{where}.{name}: it is missing"
        for name, one in value.items():
            if name in schema["properties"]:
                yield from faults(
                    api, schema["properties"][name], one, f"{where}.{name}"
                )
            else:
                yield f"{where}.{name}: nobody has written this down"


def check(api: Json, question: Question, answer: Answer) -> Iterator[str]:
    for path, item in api["paths"].items():
        if re.fullmatch(re.sub(r"{.*?}", "[^/]+", path), question.path):
            for method in METHODS & item.keys():
                if method.upper() == question.method:
                    responses = item[method]["responses"]
                    known = responses.get(str(answer.status), responses["default"])
                    where = f"{question.method} {path} {answer.status}"
                    yield from faults(api, body(api, known), answer.body, where)
                    return
    if answer.status not in {404, 405}:
        yield f"{question.method} {question.path}: nobody has written this down"


def conversation() -> Iterator[Question]:
    """One question of every kind, good ones and bad ones."""
    for number in range(5):
        words = json.dumps({"from": "station", "to": "castle"}).encode()
        key = {"Idempotency-Key": f"guest {number}"}
        yield Question("POST", "/rides", headers=key, body=words)
        yield Question("POST", "/rides", headers=key, body=words)
    yield Question("POST", "/rides", body=words)
    yield Question(
        "POST", "/rides", headers=key, body=words.replace(b"castle", b"airport")
    )
    yield Question("POST", "/rides", body=b'{"from": "castel"}')
    yield Question("POST", "/rides", body=b"a car, please")
    yield Question("GET", "/rides")
    yield Question("GET", "/rides", {"limit": "2"})
    yield Question("GET", "/rides", {"limit": "many"})
    yield Question("GET", "/rides", {"after": "yesterday"})
    yield Question("GET", "/rides/1")
    yield Question("GET", "/rides/99")
    yield Question("PUT", "/rides/2/cancellation")
    yield Question("PUT", "/rides/2/cancellation")
    yield Question("PUT", "/rides/3/cancellation")
    yield Question("DELETE", "/rides")
    yield Question("GET", "/taxis")


def compare(door: Callable[[Question], Answer]) -> tuple[int, list[str]]:
    questions = list(conversation())
    found = [fault for one in questions for fault in check(API, one, door(one))]
    return len(questions), list(dict.fromkeys(found))


def main() -> None:
    door = Door(":memory:", lambda: datetime(2026, 12, 18, 22, 52, tzinfo=UTC))
    questions = conversation()
    for _ in range(10):
        door(next(questions))
    door.shelf.move(3, "arrived")
    asked, found = compare(door)
    print(f"{asked} questions, {len(found)} faults")

    print("\nOscar has added the driver, and has told nobody")

    def oscar(question: Question) -> Answer:
        answer = door(question)
        if (
            isinstance(answer.body, dict)
            and "state" in answer.body
            and answer.status < 300
        ):
            return Answer(
                answer.status, {**answer.body, "driver": "Ben"}, answer.headers
            )
        return answer

    for fault in compare(oscar)[1]:
        print(f"  {fault}")


if __name__ == "__main__":
    main()
