"""Takes 10 MiB more, again and again, until somebody says no."""

import sys

pieces: list[bytes] = []
try:
    while True:
        pieces.append(b"x" * (10 * 2**20))
        print(f"{len(pieces) * 10}", end=" ", flush=True)
except MemoryError:
    pieces.clear()
    sys.exit("MiB, and then: MemoryError")
