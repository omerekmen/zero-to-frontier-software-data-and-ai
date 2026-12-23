"""Part III: download the three public datasets used besides the generated rides, and record checksums.

All three come from the seaborn-data repository on GitHub. Palmer penguins: Horst, Hill and Gorman (2020),
CC0. Airline passengers: monthly totals 1949-1960, the classic series of Box and Jenkins. Anscombe's quartet:
four small datasets from Anscombe (1973), used in chapter 3.4.
"""

import hashlib
import urllib.request
from pathlib import Path

BASE = "https://raw.githubusercontent.com/mwaskom/seaborn-data/master/"
out = Path("data")
out.mkdir(exist_ok=True)
for name in ("penguins.csv", "flights.csv", "anscombe.csv"):
    path = out / name
    with urllib.request.urlopen(BASE + name, timeout=30) as response:
        path.write_bytes(response.read())
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    rows = len(path.read_text().splitlines()) - 1
    print(f"{name:<13} {rows:>4} rows  sha256 {digest[:16]}")
