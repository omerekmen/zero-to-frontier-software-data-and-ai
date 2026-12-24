"""Writes four real messages into files, for the programs in Rust."""

from pathlib import Path

from messages import Kind, Message, write
from name_server import answer
from world import HERE
from zones import load

FOLDER = Path(__file__).parent / "names" / "samples"

for file, zone, name, kind in (
    ("address", "rides.example", "rides.example.", Kind.A),
    ("sign", "example", "rides.example.", Kind.A),
    ("mail", "rides.example", "rides.example.", Kind.MX),
    ("start", "rides.example", "nobody.rides.example.", Kind.A),
):
    question = Message(0x1A2B, name, kind, room=1232)
    data = write(answer([load(HERE / f"{zone}.zone")], question))
    (FOLDER / f"{file}.bin").write_bytes(data)
    print(f"{file:10}{len(data):4} bytes")
