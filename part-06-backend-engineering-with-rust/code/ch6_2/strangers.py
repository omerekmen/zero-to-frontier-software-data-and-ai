"""Five thousand strangers write one sign every four seconds, and never finish their letters.

The old server is the one from chapter 6.1, with a thread for each phone. The new one has tasks.
"""

from pathlib import Path
from socket import socket
from statistics import median
from time import perf_counter, sleep

from house import NEW, OLD, Server, ask, build, call, office, server

STRANGERS = 5_000
SECONDS = 15


def state(rides: Server, word: str) -> int:
    """What the kernel says about the server: its threads, or its memory in KiB."""
    text = Path(f"/proc/{rides.process.pid}/status").read_text()
    return next(int(s.split()[1]) for s in text.splitlines() if s.startswith(word))


def still_there(phone: socket) -> bool:
    """If the server has hung up, it has sent us the end."""
    phone.setblocking(False)
    try:
        return phone.recv(1) != b""
    except BlockingIOError:
        return True
    except ConnectionResetError:
        return False


def write_a_sign(phone: socket) -> None:
    """One more sign. Perhaps nobody listens any more."""
    try:
        phone.send(b"x")
    except ConnectionError:
        pass


def visit(rides: Server) -> tuple[int, float, float, int]:
    """Threads, memory for each stranger, the typical answer for Ana, and who is still there."""
    ask(rides.port, "GET /things", "ana-17")
    before, begin, phones = state(rides, "VmRSS"), perf_counter(), []
    for n in range(STRANGERS):
        phones.append(call(rides.port))
        write_a_sign(phones[-1])
        if n % 100 == 99:
            sleep(0.01)  # no more than a hundred at once, because the queue is short
    sleep(max(0, begin + 3 - perf_counter()))
    threads = state(rides, "Threads")
    memory = (state(rides, "VmRSS") - before) / STRANGERS
    ana = median(ask(rides.port, "GET /things", "ana-17")[2] for _ in range(200))
    for second in range(4, SECONDS, 4):
        sleep(max(0, begin + second - perf_counter()))
        for phone in phones:
            write_a_sign(phone)
    sleep(max(0, begin + SECONDS - perf_counter()))
    there = sum(map(still_there, phones))
    for phone in phones:
        phone.close()
    return threads, memory, ana, there


def main() -> None:
    """The same visit for both servers."""
    print(f"{STRANGERS:,} strangers, and one sign every four seconds\n")
    print(
        f"           threads   for each stranger   Ana waits   there after {SECONDS} s"
    )
    for name, workspace in (("6.1", OLD), ("6.2", NEW)):
        with office() as folder, server(build(workspace), folder) as rides:
            threads, memory, ana, there = visit(rides)
        print(f"{name:11}{threads:7,}{memory:16.1f} KiB{ana:9.2f} ms{there:18,}")


if __name__ == "__main__":
    main()
