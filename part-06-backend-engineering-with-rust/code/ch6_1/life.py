"""Where does a request spend its time, inside the house?

Ana gets 5,000 things back, one after the other. The server writes down for every letter how
long each station took, and the phone looks at its own watch.
"""

from statistics import median
from time import perf_counter

from house import ask, build, office, server

TAPS = 5_000
FOUND = "".join(f"found {n} 7 10 umbrella number {n}\n" for n in range(TAPS))
WHAT = {
    "read": "read the letter",
    "who": "who is she?",
    "decide": "is it hers? what does it cost? is it free?",
    "store": "wait until the disk has it",
    "answer": "write the answer",
}


def main() -> None:
    """Tap 5,000 times, and print the typical time of every station."""
    program = build()
    outside = []
    with office(FOUND) as folder:
        with server(program, folder) as port:
            for n in range(TAPS):
                begin = perf_counter()
                status, _ = ask(port, f"POST /things/{n}/bring", "ana-17")
                outside.append(1e6 * (perf_counter() - begin))
                assert status == 201
        stored = (folder / "day.log").read_text().count("bring ")
        lines = [
            line
            for line in (folder / "server.log").read_text().splitlines()
            if "bring" in line
        ]
    assert stored == len(lines) == TAPS
    print(f"{TAPS:,} letters, {stored:,} promises in day.log\n")
    print(
        "station   what happens                                 typical    1 of 100 needs more than"
    )
    inside = 0.0
    for name, what in WHAT.items():
        times = sorted(
            int(word.partition("=")[2])
            for line in lines
            for word in line.split()
            if word.startswith(name + "=")
        )
        inside += median(times)
        print(
            f"{name:10}{what:43}{median(times):6.0f} µs{times[99 * TAPS // 100]:20} µs"
        )
    print(f"\ninside the house, all together {inside:.0f} µs")
    print(f"and for a phone on the same table {median(outside):.0f} µs")


if __name__ == "__main__":
    main()
