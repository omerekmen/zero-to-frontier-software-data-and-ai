"""The same hat in both languages, sign by sign.

python pieces.py
"""

import json
from collections.abc import Iterator
from typing import Any

from google.protobuf.message import Message

from houses import opened
from phone import badge, phone
from promise import lost_pb2 as say


def fields(message: Message) -> Iterator[tuple[int, str, bytes]]:
    """For every field: its number, its name, and its signs."""
    for field, value in message.ListFields():
        only = type(message)()
        if isinstance(value, Message):
            getattr(only, field.name).CopyFrom(value)
        else:
            setattr(only, field.name, value)
        yield field.number, field.name, only.SerializeToString()


def short(value: Any) -> str:
    """JSON without spaces, as our house writes it."""
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def main() -> None:
    with opened("rust") as house, phone(house) as lost:
        hat = house.ask("GET /v1/things/5").json()
        same = lost.GetThing(say.GetThingRequest(thing="5"), metadata=badge()).thing
    signs = {name: (number, text) for number, name, text in fields(same)}
    print(f"{'JSON':42}{'signs':>5}   {'protobuf':44}{'signs':>5}")
    for name, value in hat.items():
        text = f"{short(name)}:{short(value)}"
        _number, there = signs[name]
        print(f"{text:42}{len(text):>5}   {there.hex(' ')[:41]:44}{len(there):>5}")
    print(f"{'and { , , , , }':42}{6:>5}")
    print(f"{'':42}{len(short(hat)):>5}   {'':44}{len(same.SerializeToString()):>5}")


if __name__ == "__main__":
    main()
