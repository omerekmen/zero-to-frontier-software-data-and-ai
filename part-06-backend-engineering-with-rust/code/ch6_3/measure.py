"""axum against actix-web, with hyper and our own reader beside them.

    python measure.py PART ...

Every part is one question. The numbers of the clock belong to this computer. The counted numbers
(instructions, calls) are the same everywhere, if the versions are the same.
"""

import json
import os
import re
import resource
import signal
import socket
import statistics
import subprocess
import sys
from collections import Counter
from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter, sleep
from typing import Any

from doors import (
    HERE,
    NOTE,
    RUST,
    SMALL,
    Door,
    Phone,
    ask,
    build,
    cores,
    letter,
    office,
    opened,
    small,
)
from ways import STACKS, open_door, way_to

JSON = "application/json"
WISHES = {
    "health": letter("GET /health"),
    "things": letter("GET /things", "ana-17"),
    "bring": letter("POST /things/3/bring", "ana-17", NOTE, content_type=JSON),
}
TINY = {"/": letter("GET /"), "/things/3": letter("GET /things/3")}
ROUNDS = 21


def rides(name: str) -> str:
    """The program behind one of our own doors."""
    return str(build(HERE / "rides") / name)


def tiny(name: str) -> str:
    """The program behind a small house."""
    return str(build(HERE / "others") / f"small_{name}")


def crowd(
    port: int, letter: bytes, folder: Path, *how: str, core: list[int]
) -> dict[str, Any]:
    """Let a crowd write this letter, and give back what its clock says."""
    file = folder / "letter.txt"
    file.write_bytes(letter)
    call = [*cores(*core), rides("crowd"), str(port), str(file), *how]
    out = subprocess.run(call, check=True, stdout=subprocess.PIPE).stdout
    report: dict[str, Any] = json.loads(out)
    return report


def busy(pid: int) -> float:
    """How many microseconds have all threads of this program worked until now?"""
    total = 0
    for thread in Path(f"/proc/{pid}/task").iterdir():
        total += int((thread / "schedstat").read_text().split()[0])
    return total / 1e3


@contextmanager
def all_open(
    names: list[str], ours: bool, *core: int
) -> Iterator[dict[str, tuple[Door, Path]]]:
    """All doors at the same time. Whoever is not asked needs no time."""
    doors = {}
    with ExitStack() as stack:
        for name in names:
            folder = stack.enter_context(office())
            if ours:
                way = opened([*cores(*core), rides(name)], folder, bank=1)
            else:
                way = small([*cores(*core), tiny(name)], folder / "server.log")
            doors[name] = stack.enter_context(way), folder
        yield doors


def row(*cells: object) -> None:
    """One line of a table."""
    print(f"{cells[0]!s:<12}" + "".join(f"{cell!s:>14}" for cell in cells[1:]))


def work(door: Door, folder: Path, signs: bytes, core: int) -> float:
    """For one second, 64 lines write as much as they can. How long does the server work a letter?"""
    before = busy(door.process.pid)
    report = crowd(door.port, signs, folder, "seconds=1", "warm=0", core=[core])
    assert set(report["statuses"]) == {"200"}, report
    answers: int = report["answers"]
    return (busy(door.process.pid) - before) / answers


def speed(names: list[str], ours: bool, wishes: dict[str, bytes]) -> None:
    """How much work is one letter? The crowd and the server share one core. `traps` says why."""
    print(
        f"one core for the crowd and the server; 64 lines; {ROUNDS} rounds of one second"
    )
    got: dict[tuple[str, str], list[float]] = {}
    with all_open(names, ours, 0) as doors:
        for door, _ in doors.values():
            for signs in wishes.values():  # the first tap is not the same as all others
                with Phone(door.port) as phone:
                    phone.write(signs)
                    phone.read()
        for _ in range(ROUNDS):
            for name, (door, folder) in doors.items():
                for wish, signs in wishes.items():
                    got.setdefault((name, wish), []).append(
                        work(door, folder, signs, core=0)
                    )
    for title in wishes:
        print()
        row(title, "µs a letter", "calm half", "letters/s")
        for name in names:
            low, middle, high = statistics.quantiles(got[name, title], n=4)
            row(name, f"{middle:.2f}", f"{low:.2f}-{high:.2f}", f"{1e6 / middle:,.0f}")


def traps() -> None:
    """Two ways to measure that look right, and are not."""
    print(
        "the same server, 21 rounds: does the crowd sit on the other core, or on the same one?"
    )
    row("µs a letter", "calmest", "middle", "wildest")
    with all_open(["axum"], False, 0) as doors:
        door, folder = doors["axum"]
        for title, core in (("two cores", 1), ("one core", 0)):
            works = [work(door, folder, TINY["/"], core) for _ in range(ROUNDS)]
            row(title, *(f"{f(works):.1f}" for f in (min, statistics.median, max)))
    print(
        "\ninstructions for one letter: is cleared memory counted byte by byte, or fairly?"
    )
    row("", "by byte", "fairly")
    for name in ("axum", "actix"):
        row(
            name,
            *(f"{each(tiny(name), TINY['/'], fair):,.0f}" for fair in (False, True)),
        )


def counted(names: list[str], ours: bool, wishes: dict[str, bytes]) -> None:
    """How many instructions, and how many calls into the system, does one letter need?"""
    print("for one letter, on one line, one after the other")
    for wish, signs in wishes.items():
        print()
        row(wish, "instructions", "calls")
        for name in names:
            program = rides(name) if ours else tiny(name)
            few, many = (calls(program, signs, count) for count in (500, 1_500))
            some = {call: (many[call] - few[call]) / 1_000 for call in many}
            texts = [
                f"{call} {count:.1f}" for call, count in some.items() if count > 0.05
            ]
            print(
                f"{name:<12}{each(program, signs):>14,.0f}   {', '.join(sorted(texts))}"
            )


def each(program: str, signs: bytes, fair: bool = True) -> float:
    """The instructions of one letter: 1,500 letters minus 500 letters, divided by 1,000.

    So nothing of the beginning and of the end is in it.
    """
    few, many = (instructions(program, signs, count, fair) for count in (500, 1_500))
    return (many - few) / 1_000


def write(
    program: str, signs: bytes, count: int, tool: list[str], folder: Path
) -> None:
    """Write so many letters to a server that runs inside another tool."""
    if "small_" in program:
        way = small([*tool, program], folder / "server.log")
    else:
        way = opened([*tool, program], folder, bank=1)
    with way as door:
        with Phone(door.port, patience=60) as phone:
            for _ in range(count):
                phone.write(signs)
                assert phone.read().status in (200, 201)
        children = Path(
            f"/proc/{door.process.pid}/task/{door.process.pid}/children"
        ).read_text()
        os.kill(
            int(children.split()[0]) if children else door.process.pid, signal.SIGINT
        )
        door.process.wait(timeout=60)


def instructions(program: str, signs: bytes, count: int, fair: bool) -> int:
    """valgrind counts every instruction of the program. The work of the system is not in it.

    One of the instructions of this processor fills a whole area with zeros. valgrind counts it
    once for every byte, and this would not be fair. So we tell the library not to use it.
    """
    with office() as folder:
        log = folder / "valgrind.log"
        rare = ":".join(
            f"glibc.cpu.x86_rep_{it}_threshold=1000000000" for it in ("stosb", "movsb")
        )
        tool = ["env", f"GLIBC_TUNABLES={rare}"] if fair else []
        tool += ["valgrind", "--tool=cachegrind"]
        tool += [
            "--cache-sim=no",
            f"--log-file={log}",
            "--cachegrind-out-file=/dev/null",
        ]
        write(program, signs, count, tool, folder)
        found = re.search(r"I\s+refs:\s+([\d,]+)", log.read_text())
        assert found
        return int(found[1].replace(",", ""))


def boxes() -> None:
    """How often does one letter ask for a new piece of memory?"""
    print("new pieces of memory for one letter")
    houses = [(name, rides(name), WISHES["bring"]) for name in RUST]
    houses += [(name, tiny(name), TINY["/"]) for name in ("hyper", "axum", "actix")]
    for name, program, signs in houses:
        few, many = (pieces(program, signs, count) for count in (500, 1_500))
        wish = signs.decode().split(" HTTP")[0]
        print(f"{name:<12}{wish:<24}{(many - few) / 1_000:>6.1f}")


def pieces(program: str, signs: bytes, count: int) -> int:
    """valgrind also counts how often a program asks for memory."""
    with office() as folder:
        log = folder / "valgrind.log"
        write(program, signs, count, ["valgrind", f"--log-file={log}"], folder)
        found = re.search(r"total heap usage: ([\d,]+) allocs", log.read_text())
        assert found
        return int(found[1].replace(",", ""))


@contextmanager
def told(**words: str) -> Iterator[None]:
    """Whatever starts now finds these words in its environment."""
    os.environ.update(words)
    try:
        yield
    finally:
        for word in words:
            del os.environ[word]


def envelopes() -> None:
    """What does one more envelope cost? It writes one word on the answer, and nothing else."""
    signs, counts = TINY["/"], (0, 1, 2, 4, 8)
    ways = [("axum", way) for way in ("one by one", "together", "services")]
    ways += [("actix", "")]
    print("instructions for one letter, if so many envelopes lie around the house")
    needs: list[list[float]] = []
    for name, way in ways:
        needs.append([])
        for count in counts:
            with told(WAY=way, ENVELOPES=str(count)):
                needs[-1].append(each(tiny(f"{name}_envelopes"), signs))
    with ExitStack() as stack, told(ENVELOPES=str(counts[-1])):
        doors = []
        for name, way in ways:
            folder = stack.enter_context(office())
            start = [*cores(0), tiny(f"{name}_envelopes")]
            with told(WAY=way):
                house = stack.enter_context(small(start, folder / "server.log"))
            doors.append((house, folder))
        rounds = [
            [work(door, folder, signs, core=0) for door, folder in doors]
            for _ in range(ROUNDS)
        ]
    times = [statistics.median(works) for works in zip(*rounds, strict=True)]
    print(f"{'':<18}" + "".join(f"{count:>9}" for count in counts) + "   8, in µs")
    for (name, way), need, time in zip(ways, needs, times, strict=True):
        title = f"{name}, {way}" if way else name
        cells = "".join(f"{one:>9,.0f}" for one in need)
        print(f"{title:<18}{cells}{time:>11.2f}")


def calls(program: str, signs: bytes, count: int) -> Counter[str]:
    """strace counts how often the program asks the system for something."""
    with office() as folder:
        log = folder / "strace.log"
        write(program, signs, count, ["strace", "-f", "-c", "-o", str(log)], folder)
        words = [line.split() for line in log.read_text().splitlines()]
        rows = [w for w in words if len(w) >= 5 and w[3].isdigit() and w[-1] != "total"]
        return Counter({w[-1]: int(w[3]) for w in rows})


def calm(names: list[str]) -> None:
    """An evening is not a race: 5,000 letters in a second, and the server may use both cores."""
    print(
        f"5,000 letters in a second on 200 lines, two cores, {ROUNDS} rounds of two seconds"
    )
    got: dict[str, list[tuple[float, float, float]]] = {}
    with all_open(names, True) as doors:
        for _ in range(ROUNDS):
            for name, (door, folder) in doors.items():
                before = busy(door.process.pid)
                how = ("rate=5000", "lines=200", "seconds=2", "warm=0")
                report = crowd(door.port, WISHES["things"], folder, *how, core=[0, 1])
                work = (busy(door.process.pid) - before) / report["answers"]
                got.setdefault(name, []).append((work, report["p50"], report["p99"]))
    row("things", "µs a letter", "best", "half, ms", "99 of 100")
    for name, rounds in got.items():
        works, halves, slow = zip(*rounds, strict=True)
        middle = statistics.median
        row(
            name,
            f"{middle(works):.1f}",
            f"{min(works):.1f}",
            f"{middle(halves):.2f}",
            f"{middle(slow):.2f}",
        )


def heavy() -> None:
    """Once in a second, somebody asks for something that needs 300 milliseconds of pure work."""
    print(
        "200 guests with 2,000 small letters in a second, and one heavy letter; 20 seconds"
    )
    row("", "path", "late", "99 of 100", "longest, ms")
    for name in SMALL:
        for path in ("/heavy", "/aside") if name in ("axum", "actix") else ("/heavy",):
            report = beside(name, path, 2_000, 20)
            row(name, path, *report)
    print("\nand if the house is less busy, or busier? 8 seconds each")
    row("", "letters/s", "late", "99 of 100", "longest, ms")
    for name in ("axum", "axum_alone", "actix"):
        for rate in (500, 2_000, 10_000, 20_000, 40_000):
            row(name, f"{rate:,}", *beside(name, "/heavy", rate, 8))
    print("\nand if there are more workers? 2,000 letters in a second, 20 seconds each")
    row("", "workers", "late", "99 of 100", "longest, ms")
    for name in ("axum", "actix"):
        for workers in (2, 4, 8):
            row(name, workers, *beside(name, "/heavy", 2_000, 20, workers))


def beside(
    name: str, path: str, rate: int, seconds: int, workers: int = 2
) -> tuple[str, str, str]:
    """How long do the small letters wait beside a heavy one? Late is more than 50 milliseconds."""
    program = ["env", f"TOKIO_WORKER_THREADS={workers}", tiny(name)]
    with office() as folder, small(program, folder / "server.log") as door:
        file = folder / "heavy.txt"
        file.write_bytes(letter(f"GET {path}"))
        call = [rides("crowd"), str(door.port), str(file)]
        call += ["rate=1", "lines=3", f"seconds={seconds + 1}", "warm=0"]
        with subprocess.Popen(call, stdout=subprocess.DEVNULL):
            how = (
                f"rate={rate}",
                "lines=200",
                f"seconds={seconds}",
                "warm=0",
                "late=50",
            )
            report = crowd(door.port, TINY["/"], folder, *how, core=[0, 1])
    return f"{report['late']:.1%}", f"{report['p99']:.0f}", f"{report['longest']:.0f}"


def evening(names: list[str]) -> None:
    """500 guests in a second tap for the first time, and the bank needs 250 milliseconds."""
    print("500 first taps in a second, 10 seconds, and the bank needs 250 ms")
    row("", "half, ms", "99 of 100", "longest", "answers")
    for name in names:
        with office(people=6_000) as folder, opened([rides(name)], folder) as door:
            signs = letter(
                "POST /things/{n}/bring", "badge-{n}", NOTE, content_type=JSON
            )
            how = ("rate=500", "lines=400", "seconds=10", "from=1000", "to=7000")
            report = crowd(door.port, signs, folder, *how, core=[0, 1])
            row(
                name,
                f"{report['p50']:.0f}",
                f"{report['p99']:.0f}",
                f"{report['longest']:.0f}",
                json.dumps(report["statuses"]).strip("{}").replace('"', ""),
            )


def idle(names: list[str]) -> None:
    """10,000 people open a line, ask once, and then only sit there. How much room do they need?"""
    lines = 10_000
    _, most = resource.getrlimit(resource.RLIMIT_NOFILE)
    resource.setrlimit(resource.RLIMIT_NOFILE, (most, most))
    print(f"{lines:,} lines, one letter on each of them, and then silence")
    row("", "empty, MB", "full, MB", "KB a line", "the end, s")
    for name in names:
        with office() as folder, opened([rides(name)], folder) as door:
            pid = door.process.pid
            empty = room(pid)
            phones = []
            for _ in range(lines):
                phone = socket.create_connection(("127.0.0.1", door.port))
                phone.sendall(WISHES["things"])
                phone.recv(4_096)
                phones.append(phone)
            full = room(pid)
            begin = perf_counter()
            door.process.send_signal(signal.SIGTERM)
            door.process.wait(timeout=60)
            end = perf_counter() - begin
            for phone in phones:
                phone.close()
            row(
                name,
                f"{empty / 1e3:.1f}",
                f"{full / 1e3:.1f}",
                f"{(full - empty) / lines:.1f}",
                f"{end:.1f}",
            )


def room(pid: int) -> int:
    """The memory that a program really uses, in kilobytes."""
    found = re.search(r"VmRSS:\s+(\d+) kB", Path(f"/proc/{pid}/status").read_text())
    assert found
    return int(found[1])


def no(names: list[str]) -> None:
    """Somebody sends a photo that is much too long, and does not ask first. Does he hear our no?"""
    tries = 100
    print(
        f"{tries} photos of 3 MB, 64 KB in half a millisecond: how often is the 413 heard?"
    )
    row("", "", "hasty phone", "careful phone")
    signs = letter("PUT /things/3/photo", "ana-17", os.urandom(3_000_000))
    for name in names:
        for way in (
            ([], ["env", "RUDE=1"]) if name in ("with_hyper", "with_axum") else ([],)
        ):
            with office() as folder, opened([*way, rides(name)], folder) as door:
                heard = [
                    sum(hears(door.port, signs, careful) == 413 for _ in range(tries))
                    for careful in (False, True)
                ]
            row(name, "slams" if way else "", *heard)


def hears(port: int, signs: bytes, careful: bool) -> int:
    """The number of the answer, or 0 for *the line is dead*.

    If the line breaks while he is still writing, a hasty phone gives up. A careful one looks
    first whether somebody has said something before.
    """
    with Phone(port) as phone:
        try:
            for begin in range(0, len(signs), 65_536):
                phone.write(signs[begin : begin + 65_536])
                sleep(0.000_5)
        except OSError:
            if not careful:
                return 0
        try:
            return phone.read().status
        except OSError, EOFError:
            return 0


def bring(folder: Path, name: str) -> set[str]:
    """All packages of others that cargo needs for this program."""
    call = [
        "cargo",
        "tree",
        "-e",
        "normal,build",
        "--prefix",
        "none",
        "--no-dedupe",
        "--locked",
        "-p",
    ]
    out = subprocess.run([*call, name], cwd=folder, check=True, stdout=subprocess.PIPE)
    rows = out.stdout.decode().splitlines()
    return {row.split(" (")[0] for row in rows if "(/" not in row}


def packages() -> None:
    """How many guests does each program bring along?"""
    print("packages of others")
    doors = [bring(HERE / "rides", name) for name in RUST]
    for name, guests in zip(RUST, doors, strict=True):
        print(f"{name:<18}{len(guests):>4}")
    print(f"{'all four together':<18}{len(set().union(*doors)):>4}\n")
    for name in SMALL:
        print(f"small_{name:<12}{len(bring(HERE / 'others', f'small_{name}')):>4}")


def price() -> None:
    """What does a door cost before anybody has rung?"""
    row("", "packages", "build, s", "program, KB", "our lines")
    folder = HERE / "rides"
    with TemporaryDirectory(prefix="measure-") as place:
        for name in RUST:
            target = Path(place) / name
            begin = perf_counter()
            subprocess.run(
                ["cargo", "build", "-q", "--release", "--locked", "-p", name],
                cwd=folder,
                check=True,
                env={**os.environ, "CARGO_TARGET_DIR": str(target)},
            )
            took = perf_counter() - begin
            size = (target / "release" / name).stat().st_size
            source = [file for file in (folder / "crates" / name / "src").glob("*.rs")]
            if name == "by_hand":
                source += (folder / "crates" / "letters" / "src").glob("*.rs")
            lines = [
                line.strip()
                for file in source
                for line in file.read_text().splitlines()
            ]
            code = sum(bool(line) and not line.startswith("//") for line in lines)
            guests = len(bring(folder, name))
            row(name, guests, f"{took:.0f}", f"{size / 1e3:,.0f}", code)


def languages() -> None:
    """The same house in four languages: how soon is it there, and what does it cost to run?"""
    print(
        "start: middle of 7; then 20 seconds of warming up, and 9 rounds of one second on one core"
    )
    row("", "start, s", "empty, MB", "warm, MB", "µs a letter", "letters/s")
    for name in ("with_axum", "with_actix", *STACKS):
        starts = []
        for _ in range(7):
            with office() as folder:
                begin = perf_counter()
                with open_door(name, folder) as door:
                    ask(door.port, "GET /health")
                    starts.append(perf_counter() - begin)
                    empty = room(door.process.pid)
        with (
            office() as folder,
            opened([*cores(0), *way_to(name)], folder, bank=1) as door,
        ):
            pid, works = door.process.pid, []
            # Java and C# translate their program while it runs, and this takes a while
            crowd(door.port, WISHES["things"], folder, "seconds=20", "warm=0", core=[0])
            for _ in range(9):
                before = busy(pid)
                how = ("seconds=1", "warm=0")
                report = crowd(door.port, WISHES["things"], folder, *how, core=[0])
                works.append((busy(pid) - before) / report["answers"])
            work = statistics.median(works)
            row(
                name,
                f"{statistics.median(starts):.2f}",
                f"{empty / 1e3:.0f}",
                f"{room(pid) / 1e3:.0f}",
                f"{work:.1f}",
                f"{1e6 / work:,.0f}",
            )


def paths() -> None:
    """actix-web without its feature `unicode`: then a path such as /things/{thing} is dear."""
    signs = WISHES["bring"]
    print(f"bring, with it:    {each(rides('with_actix'), signs):>8,.0f} instructions")
    with TemporaryDirectory(prefix="measure-") as place:
        call = [
            "cargo",
            "build",
            "-q",
            "--release",
            "--locked",
            "--no-default-features",
        ]
        env = {**os.environ, "CARGO_TARGET_DIR": place}
        subprocess.run(
            [*call, "-p", "with_actix"], cwd=HERE / "rides", check=True, env=env
        )
        slow = str(Path(place) / "release" / "with_actix")
        print(f"bring, without it: {each(slow, signs):>8,.0f} instructions")


def main() -> None:
    """Every word on the command line is one part."""
    parts = {
        "speed": lambda: speed(RUST, True, WISHES),
        "traps": traps,
        "boxes": boxes,
        "envelopes": envelopes,
        "small": lambda: speed(SMALL, False, TINY),
        "counted": lambda: counted(RUST, True, WISHES),
        "small_counted": lambda: counted(SMALL, False, TINY),
        "calm": lambda: calm(RUST),
        "heavy": heavy,
        "evening": lambda: evening(RUST),
        "idle": lambda: idle(RUST),
        "no": lambda: no(RUST),
        "packages": packages,
        "price": price,
        "languages": languages,
        "paths": paths,
    }
    for word in sys.argv[1:] or parts:
        parts[word]()


if __name__ == "__main__":
    main()
