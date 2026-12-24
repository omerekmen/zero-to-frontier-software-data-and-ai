"""How long does Python need to read one message? The same bytes as in speed.rs."""

import timeit
from pathlib import Path

from messages import read

SIGN = (Path(__file__).parent / "names" / "samples" / "sign.bin").read_bytes()

best = min(timeit.repeat(lambda: read(SIGN), number=20_000, repeat=5)) / 20_000
print(f"{'Python':32}{best * 1e9:8.0f} ns")
