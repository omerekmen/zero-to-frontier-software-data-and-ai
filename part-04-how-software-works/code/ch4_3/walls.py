"""What does a wall around a program cost? Needs Linux and the rights of root."""

import statistics
import subprocess
import time

ALL = ["--mount", "--uts", "--ipc", "--net", "--pid", "--fork"]
WALLS = {
    "a process": ["/bin/true"],
    "a process, started by unshare": ["unshare", "/bin/true"],
    "with its own view of the system": ["unshare", *ALL, "/bin/true"],
}
for name, command in WALLS.items():
    times = []
    for _ in range(100):
        start = time.perf_counter()
        subprocess.run(command, check=True)
        times.append(1000 * (time.perf_counter() - start))
    print(f"{name:34}{statistics.median(times):6.2f} ms")
