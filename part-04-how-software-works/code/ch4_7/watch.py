"""Asks every name server of a zone directly, because a memory would hide the truth."""

from functools import partial

from ask import ask
from messages import Code, Kind
from name_server import Door, answer
from world import HERE
from zones import read_zone


def watch(zone: str, servers: list[str]) -> bool:
    """Do all of them answer, for this zone, and with the same version?"""
    versions = {}
    for server in servers:
        try:
            reply = ask(server, zone, Kind.SOA)
        except OSError:
            print(f"  {server:12}no answer")
            continue
        if reply.answers:
            versions[server] = int(reply.answers[0].value.split()[2])
            print(f"  {server:12}version {versions[server]}")
        else:
            print(f"  {server:12}{Code(reply.code).name}: it does not know this zone")
    good = len(versions) == len(servers) and len(set(versions.values())) == 1
    print("  all is well" if good else "  SOMETHING IS WRONG")
    return good


if __name__ == "__main__":
    new = read_zone((HERE / "rides.example.zone").read_text())
    old = read_zone((HERE / "rides.example.zone").read_text().replace("2401", "2301"))
    other = read_zone((HERE / "houses.test.zone").read_text())
    doors = [
        Door(f"127.0.0.{number}", partial(answer, [zone]))
        for number, zone in ((5, new), (15, new), (25, old), (35, other))
    ]
    first, twin, late, wrong = (f"127.0.0.{number}" for number in (5, 15, 25, 35))
    for servers in (
        [first, twin],
        [first, late],
        [first, wrong],
        [first, "127.0.0.45"],
    ):
        watch("rides.example.", servers)
    for door in doors:
        door.close()
