"""Compares the three servers. Usage: compare.py PATH_OF_VISITORS (built in threads/)"""

import resource
import subprocess
import sys
import time
from pathlib import Path

PORT = "8100"
ROUNDS = {10: 100, 1_000: 50, 4_000: 5}  # visitors: rounds


def field(path: str, name: str) -> int:
    """Finds a line such as "Pss: 1234 kB" in a file of /proc."""
    lines = Path(path).read_text().splitlines()
    return next(int(line.split()[1]) for line in lines if line.startswith(name))


def memory(server: int) -> int:
    """What the server and its children use, and what the kernel needs for them (KiB)."""
    children = Path(f"/proc/{server}/task/{server}/children").read_text().split()
    own = sum(field(f"/proc/{pid}/smaps_rollup", "Pss:") for pid in [server, *children])
    kernel = ("KernelStack", "PageTables")
    return own + sum(field("/proc/meminfo", name) for name in kernel)


def measure(kind: str, visitors: int) -> None:
    server = subprocess.Popen([sys.executable, "servers.py", kind, PORT])
    time.sleep(0.5)
    before = memory(server.pid)
    client = subprocess.Popen(
        [sys.argv[1], PORT, str(visitors), str(ROUNDS[visitors])],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    assert client.stdout is not None
    first, each, per_second = client.stdout.readline().split()
    each_needs = (memory(server.pid) - before) / visitors
    client.communicate("\n")  # the visitors go home, and with them all children
    server.terminate()
    server.wait()
    line = f"{kind:10}{visitors:6}{first:>6} ms{each:>7} ms{per_second:>7}"
    print(line + (f"{each_needs:6.1f} KiB" if visitors >= 1000 else ""), flush=True)


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_NOFILE, (20_000, 20_000))  # open connections
    print("          visitors  first    round  answers  memory")
    print("                   answer          per sec.    each")
    for visitors in ROUNDS:
        for kind in "processes", "threads", "loop":
            measure(kind, visitors)
