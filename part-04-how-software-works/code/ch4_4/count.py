"""The same question in Python: which addresses ask most often? Usage: count.py LOG"""

import sys
from collections import Counter

with open(sys.argv[1]) as log:
    counts = Counter(line.split(" ", 2)[1] for line in log)
for address, count in counts.most_common(3):
    print(f"{count:7} {address}")
