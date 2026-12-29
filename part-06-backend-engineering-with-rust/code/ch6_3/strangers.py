"""People who come in and do not finish their letter. When does a server lose patience?

    python strangers.py

First the small houses, as their frameworks build them, and then our own four doors.
"""

import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, suppress
from pathlib import Path
from time import perf_counter, sleep

from doors import HERE, RUST, SMALL, Door, Phone, ask, build, letter, office, small
from ways import open_door

LIMIT = 45
HEAD = b"GET / HTTP/1.1\r\nhost: rides\r\nx: " + 100 * b"x"
BODY = letter("PUT /things/3/photo", "ana-17", content_length="1000")
FIRST = letter("GET /health")
CASES = [
    "never speaks",
    "slow head",
    "one, then silence",
    "slow photo",
    "does not listen",
]


def patience(port: int, case: str) -> str:
    """So many seconds pass until the line is dead, or until an answer tells her to go."""
    begin = perf_counter()
    with Phone(port, patience=0.95) as phone:
        signs = iter(
            {"slow head": HEAD, "slow photo": BODY + 100 * b"x"}.get(case, b"")
        )
        if case == "slow photo":
            phone.write(bytes(next(signs) for _ in BODY))
        if case == "one, then silence":
            phone.write(FIRST)
            phone.read()
        while perf_counter() - begin < LIMIT:
            try:
                sign = next(signs, None)  # one sign in a second
                if sign is not None:
                    phone.write(bytes([sign]))
                if not phone.more() or phone.table:
                    break
            except TimeoutError:
                continue
            except OSError:
                break
        else:
            return "never"
        said = phone.table[9:12].decode()
    return f"{perf_counter() - begin:.0f} s" + (f", {said}" if said else "")


def does_not_listen(door: Door) -> str:
    """She asks for eight large photos, and reads nothing. When does the server give up the line?"""

    def lines() -> int:
        """So many lines and other sockets are open at the moment."""
        found = 0
        for file in Path(f"/proc/{door.process.pid}/fd").iterdir():
            with suppress(OSError):
                found += os.readlink(file).startswith("socket:")
        return found

    ask(door.port, "PUT /things/3/photo", "ana-17", 2_000_000 * b"x")
    with Phone(door.port) as phone:
        phone.write(8 * letter("GET /things/3/photo", "ana-17"))
        begin = perf_counter()
        sleep(1)  # now the door has seen her, and her first line is gone
        before = lines()
        while perf_counter() - begin < LIMIT:
            sleep(0.2)
            if lines() < before:
                return f"{perf_counter() - begin:.0f} s"
    return "never"


def main() -> None:
    """Everybody comes at the same time, so that the whole table needs less than a minute."""
    with ExitStack() as stack, ThreadPoolExecutor(64) as people:

        def opens(name: str) -> Door:
            """A server of its own, in a folder of its own."""
            folder = stack.enter_context(office())
            if name in RUST:
                return stack.enter_context(open_door(name, folder))
            program = [str(build(HERE / "others") / f"small_{name}")]
            return stack.enter_context(small(program, folder / "server.log"))

        rows = {}
        for name in [*SMALL, *RUST]:
            port = opens(name).port
            rows[name] = {
                case: people.submit(patience, port, case) for case in CASES[:3]
            }
            if name in RUST:
                rows[name]["slow photo"] = people.submit(patience, port, "slow photo")
                rows[name]["does not listen"] = people.submit(
                    does_not_listen, opens(name)
                )
        for names, cases in ((SMALL, CASES[:3]), (RUST, CASES)):
            print(f"{'':<12}" + "".join(f"{case:>19}" for case in cases))
            for name in names:
                words = [rows[name][case].result() for case in cases]
                print(f"{name:<12}" + "".join(f"{word:>19}" for word in words))
            if names is SMALL:
                print()


if __name__ == "__main__":
    main()
