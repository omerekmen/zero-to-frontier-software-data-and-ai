"""All name servers of Rides become silent. What does the resolver still know?"""

from messages import Kind, Message, read, write
from name_server import answer
from resolver import Resolver
from world import HERE
from zones import load

ZONES = {
    f"127.0.0.{number}": [load(HERE / f"{zone}.zone")]
    for number, zone in ((2, "root"), (3, "example"), (5, "rides.example"))
}
now = 0.0
silent = False


def on_paper(server: str, name: str, kind: int) -> Message:
    if silent and server == "127.0.0.5":
        raise TimeoutError
    return answer(ZONES[server], read(write(Message(7, name, kind))))


resolver = Resolver(on_paper, clock=lambda: now)
for now, silent in ((0, False), (1800, True), (5400, True), (3 * 86400, True)):
    _, found = resolver.find("rides.example.", Kind.A)
    says = f"{found[-1].value}, for {found[-1].ttl} s" if found else "nothing"
    print(f"after {now / 60:4.0f} minutes: {says}")
