"""Chapter 2.2: the four built-in containers, and what each one is fast at."""

import csv
import sys
import timeit
from collections import Counter

# 1. The four containers
row = [5.1, 3.5, 1.4, 0.2]  # list: ordered, changeable
shape = (150, 4)  # tuple: ordered, fixed
config = {"lr": 0.01, "epochs": 20}  # dict: key -> value
labels = {"setosa", "versicolor", "virginica"}  # set: unique items, no order
print("1. Containers")
print("   list :", row, " tuple:", shape)
print("   dict :", config, " set size:", len(labels))
print("   bytes: list", sys.getsizeof(row), " tuple", sys.getsizeof(tuple(row)))

# 2. Comprehensions build containers in one expression
squares = [x * x for x in range(6)]
evens = {x for x in range(10) if x % 2 == 0}
vocab = {word: i for i, word in enumerate(["the", "cat", "sat"])}
print("2. Comprehensions")
print("   squares:", squares)
print("   evens  :", sorted(evens))
print("   vocab  :", vocab)

# 3. Counting words, by hand and with Counter
text = "the cat sat on the mat and the dog sat too"
counts: dict[str, int] = {}
for word in text.split():
    counts[word] = counts.get(word, 0) + 1
by_count = sorted(counts.items(), key=lambda item: item[1], reverse=True)
print("3. Word counts")
print("   by hand    :", by_count[:3])
print("   Counter    :", Counter(text.split()).most_common(3))


# 4. Membership: `in` scans a list but hashes into a set
def time_lookup(container: list[int] | set[int], target: int, loops: int) -> float:
    """Best of five timings of `target in container`, in seconds per lookup."""
    timer = timeit.Timer(lambda: target in container)
    return min(timer.repeat(repeat=5, number=loops)) / loops


print("4. Time for one `x in container` (worst case: x is the last item)")
sizes = [10, 100, 1_000, 10_000, 100_000, 1_000_000]
results = []
for n in sizes:
    as_list = list(range(n))
    as_set = set(as_list)
    target = n - 1
    t_list = time_lookup(as_list, target, max(1, 2_000_000 // n))
    t_set = time_lookup(as_set, target, 200_000)
    results.append(("list", n, t_list * 1e9))
    results.append(("set", n, t_set * 1e9))
    print(f"   n = {n:>9,}: list {t_list * 1e9:>13,.0f} ns   set {t_set * 1e9:6.0f} ns")

with open("ch2_2_lookup.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["container", "n", "ns_per_lookup"])
    for container, n, ns in results:
        writer.writerow([container, n, f"{ns:.1f}"])
