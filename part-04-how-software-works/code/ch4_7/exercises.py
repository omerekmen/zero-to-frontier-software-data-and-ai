"""Numbers for the answers of the exercises."""

from messages import Code, Kind, Message, write
from name_server import answer
from resolver import Resolver
from ttl import lost, questions
from world import HERE
from zones import load, read_zone

print("4. api.rides.example:", len(write(Message(1, "api.rides.example.", Kind.A))))

servers = {
    f"127.0.0.{number}": [load(HERE / f"{zone}.zone") for zone in zones]
    for number, zones in (
        (2, ["root"]),
        (3, ["example"]),
        (4, ["test"]),
        (5, ["rides.example"]),
        (6, ["houses.test", "museum.test"]),
    )
}


def small_world(server: str, name: str, kind: int) -> Message:
    return answer(servers[server], Message(1, name, kind))


resolver = Resolver(small_world)
counts = []
for name in ("houses.test.", "museum.test.", "www.rides.example.", "rides.example."):
    resolver.asked.clear()
    resolver.find(name, Kind.A)
    counts.append(len(resolver.asked))
print("5. questions:", counts)

text = (HERE / "example.zone").read_text().replace("ns1.rides  IN A", "; ns1.rides A")
servers["127.0.0.3"] = [read_zone(text)]
resolver = Resolver(small_world)
code, found = resolver.find("rides.example.", Kind.A)
print("9. without the address of ns1:", Code(code).name, found, len(resolver.asked))

print(f"12. ten minutes: {questions(600):,.0f} questions a day")
print(f"12. six hours: {questions(6 * 3600):,.0f} questions, {lost(6 * 3600):.0%} lost")
