"""Asking too early: a resolver also remembers that there was nothing."""

from messages import Kind, Message, Record, read, write
from name_server import answer
from resolver import Resolver
from world import HERE
from zones import load

NAME = "app.rides.example."
ZONES = {
    f"127.0.0.{number}": [load(HERE / f"{zone}.zone")]
    for number, zone in ((2, "root"), (3, "example"), (5, "rides.example"))
}
now = 0.0


def on_paper(server: str, name: str, kind: int) -> Message:
    question = read(write(Message(7, name, kind)))
    return answer(ZONES[server], question)


def look(who: str, resolver: Resolver) -> None:
    _, found = resolver.find(NAME, Kind.A)
    print(f"minute {now / 60:.0f}, {who:10}", found[-1].value if found else "nothing")


impatient = Resolver(on_paper, clock=lambda: now)
patient = Resolver(on_paper, clock=lambda: now)
look("impatient", impatient)
now = 60
print("minute 1, the record is written")
ZONES["127.0.0.5"][0].add(Record(NAME, Kind.A, 3600, "198.51.100.12"))
for now in (120, 240, 360):
    look("impatient", impatient)
    look("patient", patient)
