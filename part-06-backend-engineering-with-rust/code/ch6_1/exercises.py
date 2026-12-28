"""The numbers behind the answers to the exercises."""

import re
import shutil
from collections.abc import Callable
from math import prod
from pathlib import Path
from tempfile import TemporaryDirectory

from automat import evening
from house import RIDES, ask, build, office, server
from plan import AFTER, BEFORE, WISH, Station, fails, in_a_row, longest_chain, without
from walls import cargo

WALLET = {  # João writes: "I have left my wallet in a car", and sends a picture
    "way in": Station(40),
    "who is he?": Station(2, ("way in",)),
    "which ride was it?": Station(4, ("who is he?",)),
    "is it on the shelf?": Station(3, ("which ride was it?",)),
    "write it down": Station(3, ("is it on the shelf?",)),
    "phone of the driver": Station(300, ("write it down",), 0.97),
    "make the picture small": Station(220, ("write it down",)),
    "mail to João": Station(160, ("write it down",), 0.995),
    "way back": Station(40, ("write it down",)),
}
NOT_NOW = {"phone of the driver", "make the picture small", "mail to João"}

PLACE = """    let fresh = folder.join("worker.place.new");
    let mut file = File::create(&fresh)?;
    writeln!(file, "{}", begin + whole as u64)?;
    file.sync_all()?;
    fs::rename(&fresh, &place)?; // the old place, or the new one, and nothing in between
"""
JOBS = "    let jobs: Vec<String> ="


UMBRELLA, TAP = "found 3 7 10 black umbrella\n", "POST /things/3/bring"


def remembered_late(office: str) -> str:
    """While one tap waits for the disk, the next one does not know about it."""
    stored = 'let receipt = watch.station("store", || self.kept.wait(ticket))?;\n'
    late = "if let Some(it) = self.shelf().get_mut(&thing) { it.on_its_way = Some(ticket); }\n"
    office = office.replace("        lying.on_its_way = Some(ticket);\n", "")
    return office.replace(stored, stored + late)


def place_first(worker: str) -> str:
    """The worker says that everything is done, and then he does it."""
    return worker.replace(PLACE, "").replace(JOBS, PLACE + JOBS)


def always_200(server: str) -> str:
    """Nobody can see any more whether it was the first tap."""
    return server.replace("if done.first { 201 } else { 200 }", "200")


CHANGES = {
    "a: it is remembered after it is stored": ("office.rs", remembered_late),
    "b: the place first, and then the mails": ("worker.rs", place_first),
    "c: the first tap also gets the answer 200": ("server.rs", always_200),
}


def closed_gate(folder: Path) -> tuple[int, int]:
    """Nobody can load the truck while it is away. The red tests, and the trips for 10,000 people."""
    path = folder / "crates/kept/src/lib.rs"
    good = path.read_text()
    bad = good.replace(
        "            drop(yard); // while the truck is away, others can put something here\n",
        "",
    )
    bad = bad.replace(
        "            yard = self.yard();\n            yard.away = false;\n",
        "            yard.away = false;\n",
    )
    assert len(good.splitlines()) == len(bad.splitlines()) + 2
    path.write_text(bad)
    red = cargo(folder, "test", "-p", "kept").stdout.count("FAILED")
    truck = (
        "run",
        "--release",
        "-p",
        "kept",
        "--example",
        "truck",
        "--",
        str(folder / "truck.log"),
    )
    last = cargo(folder, *truck).stdout.splitlines()[-1]
    path.write_text(good)
    return red, int(last.split()[4])


def without_sync(copy: Path) -> tuple[int, int]:
    """Nobody waits for the disk any more. The red tests, and the answer after `kill -9`."""
    path = copy / "crates/kept/src/lib.rs"
    good = path.read_text()
    sync = "                .and_then(|()| self.file.sync_data());\n"
    assert good.count(sync) == 1
    path.write_text(good.replace(sync, "                ;\n"))
    red = cargo(copy, "test", "--workspace").stdout.count("FAILED")
    cargo(copy, "build", "--release")
    program = copy / "target/release/rides"
    with office(UMBRELLA) as folder:
        for _ in range(
            2
        ):  # the second server is a new one, and the first one had no goodbye
            with server(program, folder) as port:
                status, _ = ask(port, TAP, "ana-17")
    path.write_text(good)
    return red, status


def two_servers() -> tuple[list[int], int]:
    """Two servers work on the same folder, and Ana taps once at each of them."""
    program = build()
    with office(UMBRELLA) as folder:
        with server(program, folder) as one, server(program, folder) as two:
            answers = [ask(port, TAP, "ana-17")[0] for port in (one, two)]
        return answers, (folder / "day.log").read_text().count("bring 3 ")


def red_tests(folder: Path, file: str, change: Callable[[str], str]) -> list[str]:
    """Make one change, run all tests, and put everything back."""
    path = folder / "crates/rides/src" / file
    good = path.read_text()
    bad = change(good)
    assert bad != good
    path.write_text(bad)
    out = cargo(folder, "test", "-p", "rides").stdout
    path.write_text(good)
    return sorted(set(re.findall(r"^    (\w+)$", out, re.MULTILINE)))


def main() -> None:
    """Print the numbers, one exercise after the other."""
    print("2. sixty guests in an hour, three doors, at most 5 of 100 may wait")
    ahead = 0
    while (one := evening(1, ahead)).waited > 5:
        ahead += 1
    print(f"   {ahead} pieces ahead, {one.thrown_away:.1f} of 100 thrown away")
    rainy = evening(10 / 60, ahead)
    print(
        f"   on a rainy day with 10 guests in an hour: {rainy.thrown_away:.0f} of 100 thrown away"
    )

    print("5. João's wallet")
    short = without(WALLET, NOT_NOW)
    print(f"   in a row {in_a_row(WALLET)} ms, {fails(WALLET):.0f} of 1,000 fail")
    print(
        f"   the rest later {longest_chain(short)} ms, {fails(short):.0f} of 1,000 fail"
    )

    print("6. a faster bank")
    four = without(without(WISH, AFTER), BEFORE)
    for ms in (250, 125, 90, 60, 10):
        bank = four | {"bank: hold 7.20": four["bank: hold 7.20"]._replace(ms=ms)}
        print(f"   the bank needs {ms:3} ms: Ana waits {longest_chain(bank)} ms")

    print("7. a second try")
    works = [station.works for station in four.values()]
    twice = [1 - (1 - share) ** 2 for share in works]
    print(f"   one try: {1000 * (1 - prod(works)):.2f} of 1,000 fail")
    print(f"   two tries: {1000 * (1 - prod(twice)):.4f} of 1,000 fail")

    with TemporaryDirectory(prefix="exercise-") as name:
        folder = Path(name) / "rides"
        shutil.copytree(RIDES, folder, ignore=shutil.ignore_patterns("target"))
        print("9. three changes, and the tests that become red")
        for title, (file, change) in CHANGES.items():
            print(f"   {title}")
            for test in red_tests(folder, file, change):
                print(f"      {test}")

        print("10. so many wishes are in the house at the same time")
        for wait in (0.34, 3.09):
            print(f"   10,000 in a second, {wait} s each: {10_000 * wait:,.0f}")

        print("11. the gate of the yard stays closed while the truck is away")
        red, trips = closed_gate(folder)
        print(f"   {red} red tests, and {trips:,} trips for 10,000 people")

        print("12. so long may the house be closed in a month")
        month = 365.25 / 12 * 24 * 60
        for share in (99, 99.9, 99.99):
            print(f"   {share} percent: {month * (100 - share) / 100:.1f} minutes")
        print(
            f"   closed for 5 minutes every night: {100 * (1 - 5 / 1440):.2f} percent"
        )

        print(
            "13. nobody waits for the disk any more, and then two servers on one folder"
        )
        red, status = without_sync(folder)
        print(
            f"   {red} red tests, and after kill -9, the new server still says {status}"
        )
    answers, promises = two_servers()
    print(f"   {answers[0]} and {answers[1]}, and {promises} promises for one umbrella")

    print("15. a stranger sends one sign every four seconds")
    print(f"   8,192 signs are {8_192 * 4 / 3600:.1f} hours")


if __name__ == "__main__":
    main()
