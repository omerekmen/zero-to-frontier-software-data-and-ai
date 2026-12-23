"""How long does it take to start a program, let it print one line, and end it?"""

import statistics
import subprocess
import sys
import time

COMMANDS = {
    "Rust": [sys.argv[1]],
    "Python": [sys.executable, "-c", "print(705)"],
    "Python with NumPy": [sys.executable, "-c", "import numpy; print(705)"],
}
for name, command in COMMANDS.items():
    times = []
    for _ in range(60):
        start = time.perf_counter()
        subprocess.run(command, check=True, capture_output=True)
        times.append(1000 * (time.perf_counter() - start))
    print(f"{name:20}{statistics.median(times):7.1f} ms")
