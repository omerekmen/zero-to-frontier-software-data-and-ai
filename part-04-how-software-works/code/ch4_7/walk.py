"""Follows the resolver step by step: from the root to an address."""

import time

from messages import Code, Kind
from resolver import Resolver
from world import World


def walk(resolver: Resolver, name: str, kind: Kind = Kind.A) -> None:
    resolver.asked.clear()
    start = time.perf_counter()
    code, records = resolver.find(name, kind)
    took = (time.perf_counter() - start) * 1000
    print(f"{name} {kind.name}")
    for server, zone, reply in resolver.asked:
        if reply.answers:
            says = ", ".join(f"{Kind(r.kind).name} {r.value}" for r in reply.answers)
        elif reply.code == Code.NXDOMAIN:
            says = "this name does not exist"
        elif signs := [r.name for r in reply.authority if r.kind == Kind.NS]:
            says = f"ask the servers of {signs[0]}"
        else:
            says = "the name exists, but not with such a record"
        print(f"    {server}, for {zone:15}{says}")
    end = ", ".join(r.value for r in records if r.kind == kind) or Code(code).name
    print(f"    {end} (questions: {len(resolver.asked)}, {took:.1f} ms)")


if __name__ == "__main__":
    with World():
        resolver = Resolver()
        for name in (
            "rides.example.",
            "rides.example.",
            "api.rides.example.",
            "blog.rides.example.",
            "museum.test.",
            "nobody.rides.example.",
            "nobody.rides.example.",
        ):
            walk(resolver, name)
        walk(resolver, "rides.example.", Kind.AAAA)
