"""How long does it take to find the one who speaks, among many who are silent?"""

import select
import socket
import statistics
import time
from collections.abc import Callable

ROUNDS = 1_000


def measure(wait: Callable[[], list[tuple[int, int]]], pair: socket.socket) -> float:
    """The typical time of one round, in microseconds: somebody speaks, and we hear it."""
    times = []
    for _ in range(ROUNDS):
        pair.send(b"!")
        begin = time.perf_counter()
        [(who, _)] = wait()
        times.append(time.perf_counter() - begin)
        lines[who].recv(1)
    return statistics.median(times) * 1e6


lines: dict[int, socket.socket] = {}

if __name__ == "__main__":
    print("  silent       poll      epoll")
    ears = select.epoll()
    poll = select.poll()
    speaker, listener = socket.socketpair()
    crowd = [listener]
    for size in (0, 10, 100, 1_000, 9_000):
        while len(crowd) <= size:
            crowd += socket.socketpair()
        for line in crowd:
            if line.fileno() not in lines:
                lines[line.fileno()] = line
                poll.register(line, select.POLLIN)
                ears.register(line, select.EPOLLIN)
        slow, quick = measure(poll.poll, speaker), measure(ears.poll, speaker)
        print(f"{len(lines) - 1:8,}{slow:8.1f} µs{quick:8.1f} µs")
