"""How long does it take to copy a process? Its memory is shared, but its page table is copied."""

import os
import statistics
import time


def fork() -> float:
    start = time.perf_counter()
    child = os.fork()
    if child == 0:
        os._exit(0)
    seconds = time.perf_counter() - start
    os.waitpid(child, 0)
    return seconds * 1000


for size in (0, 256, 512, 1024, 2048):
    memory = b"x" * (size * 2**20)
    times = [fork() for _ in range(15)]
    print(f"{size:5} MiB: {statistics.median(times):6.2f} ms")
    del memory
