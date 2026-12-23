# 2.2 Python for ML

[Contents](../README.md) · [Part II](README.md) · [← 2.1 Programming from zero](01-programming-from-zero.md) · [2.3 NumPy and vectorization →](03-numpy-and-vectorization.md) · [Code](code/)

Chapter [2.1](01-programming-from-zero.md) wrote a program; this chapter writes the kind of Python that machine learning work is made of. It picks the right container for the data, wraps a dataset in a class the way PyTorch expects, checks the code with type hints, streams data instead of loading it all, and pins the environment so the code runs the same next month. It ends at L3 with packaging and with what the interpreter does underneath, including why threads rarely speed up Python code.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | Data structures; Files and text | Choose between a list, tuple, dict and set by what you need to do with them; read and write CSV and JSON |
| L2 | Classes; Type hints; Iterators and generators; Environments; Notebooks | Write a dataset class that PyTorch could use, type-check a project, stream data in batches, and recreate an environment exactly |
| L3 | Packaging; How Python runs your code | Ship code as an installable package, and judge when threads, processes or a free-threaded build will help |

**Prerequisites.** Chapter [2.1](01-programming-from-zero.md). The L3 layer on threads assumes you know what a CPU core is.

## [L1] Data structures

Python has four built-in containers, and choosing between them is mostly a question of what you will ask of the data: its order, whether it changes, and how you will look things up.

| Container | Written | Ordered | Changeable | Duplicates | Fast lookup by | Use it for |
| --- | --- | --- | --- | --- | --- | --- |
| `list` | `[5.1, 3.5]` | Yes | Yes | Allowed | Position | Sequences that grow: rows, a loss history |
| `tuple` | `(150, 4)` | Yes | No | Allowed | Position | Fixed records: an array shape, a pair from `zip`, a dictionary key |
| `dict` | `{"lr": 0.01}` | Insertion order | Yes | Keys unique | Key | Settings, vocabularies, counts |
| `set` | `{"cat", "dog"}` | No | Yes | Removed | Value | Membership tests, removing duplicates |

A tuple is a list that cannot change. That costs nothing and buys two things: code that receives a tuple knows nobody will alter it, and a tuple can be a dictionary key or a set member where a list cannot. It is also slightly smaller: the script measures 80 bytes for a tuple of four floats against 88 for the same list (since Python 3.14 a tuple also caches its hash, which costs 8 bytes) (the container alone, not counting the floats inside).

### Comprehensions

A *comprehension* builds a container from a loop in one expression. `[x * x for x in range(6)]` gives `[0, 1, 4, 9, 16, 25]`; a condition filters, as in `{x for x in range(10) if x % 2 == 0}`; and `{word: i for i, word in enumerate(words)}` builds a vocabulary that maps each word to an index, the first step of every text model.

Counting is the other everyday pattern. `counts[word] = counts.get(word, 0) + 1` adds one to a count that starts at 0, and `collections.Counter` does the same in one call; both find “the” three times in the script's sentence.

### Why lookups differ

`x in some_list` checks the items one by one until it finds `x`, so the time grows with the length of the list. A set or dictionary instead stores each item in a *hash table*: `hash(x)` turns the item into a number that says where in the table to look, so a lookup takes about the same time however many items there are. That is why set members and dictionary keys must be *hashable*: numbers, strings and tuples of them are, but `{[1, 2]}` raises `TypeError: unhashable type: 'list'`, because a list could change after its hash was taken.

The practical rule: if you test membership inside a loop, build a set first. Building it takes one pass over the data, and every lookup after that is fast. Deduplicating a training set, filtering a vocabulary and joining two datasets by ID all rely on this.

```python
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
```

Output:

```text
1. Containers
   list : [5.1, 3.5, 1.4, 0.2]  tuple: (150, 4)
   dict : {'lr': 0.01, 'epochs': 20}  set size: 3
   bytes: list 88  tuple 80
2. Comprehensions
   squares: [0, 1, 4, 9, 16, 25]
   evens  : [0, 2, 4, 6, 8]
   vocab  : {'the': 0, 'cat': 1, 'sat': 2}
3. Word counts
   by hand    : [('the', 3), ('sat', 2), ('cat', 1)]
   Counter    : [('the', 3), ('sat', 2), ('cat', 1)]
4. Time for one `x in container` (worst case: x is the last item)
   n =        10: list            70 ns   set     25 ns
   n =       100: list           551 ns   set     25 ns
   n =     1,000: list         5,137 ns   set     25 ns
   n =    10,000: list        52,756 ns   set     33 ns
   n =   100,000: list       545,170 ns   set     33 ns
   n = 1,000,000: list     9,157,659 ns   set     33 ns
```

![A set finds an item in about 30 ns at any size; a list needs 9 ms at a million. ch2_2_lookup.csv, written by ch2_2_structures.py · the run shown above, best of 5 repeats per point](images/02-1-a-set-finds-an-item-in.png)

*ch2\_2\_lookup.csv, written by ch2\_2\_structures.py · the run shown above, best of 5 repeats per point*

**Reading it.** Each tenfold increase in the list makes a lookup about ten times slower, roughly 5 ns for every item scanned, while the set stays at 25 to 33 ns from ten items to a million. Over four runs the list took 6.0 to 11.0 ms at a million items, the size where the runs varied most, and the set 24 to 41 ns at every size, so at that size the set is more than 100,000 times faster. Two details in the code matter. `timeit` runs each lookup many times and the script keeps the best of five repeats, because a single measurement is mostly noise. And the target is the last item, the worst case for a list; a target near the front would be found quickly, which is why a list can look fine in a small test and fail at full size.

## [L1] Files and text

Data arrives in files, and three standard modules cover most small jobs: `pathlib` to name files, `csv` for tables and `json` for settings and results. Bigger tables belong to pandas and Polars (2.4) and arrays to NumPy's own format (2.3), but the habits below carry over.

- **Name files with `Path`.** `Path("data") / "iris.csv"` joins path parts with the right separator on Windows, macOS and Linux, and a path object knows its `.stem`, `.suffix` and `.parent`.
- **Open files with `with`.** The block closes the file when it ends, even if an error happens inside it, so data is flushed to disk and the file is not left locked.
- **Say the encoding.** Write `encoding="utf-8"`. Python 3.15 makes UTF-8 the default everywhere ([PEP 686](https://peps.python.org/pep-0686/)), but older versions on Windows fall back to the local code page, which garbles any non-English text.
- **Convert what you read.** The `csv` module returns every field as a string. Forgetting `float(...)` is the most common bug in hand-written loaders: `"1.4" + "4.7"` is `"1.44.7"`, not 6.1.

```python
"""Chapter 2.2: reading and writing files with pathlib, csv and json."""

import csv
import json
import tempfile
from pathlib import Path

rows = [
    {"sepal_length": 5.1, "petal_length": 1.4, "species": "setosa"},
    {"sepal_length": 4.9, "petal_length": 1.4, "species": "setosa"},
    {"sepal_length": 7.0, "petal_length": 4.7, "species": "versicolor"},
    {"sepal_length": 6.4, "petal_length": 4.5, "species": "versicolor"},
    {"sepal_length": 6.3, "petal_length": 6.0, "species": "virginica"},
    {"sepal_length": 5.8, "petal_length": 5.1, "species": "virginica"},
]

with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp) / "project"
    (folder / "data").mkdir(parents=True)  # / joins path parts on any system

    # 1. Write a CSV file; `with` closes it even if an error happens
    csv_path = folder / "data" / "iris_sample.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["sepal_length", "petal_length", "species"]
        )
        writer.writeheader()
        writer.writerows(rows)
    print("1. Wrote", csv_path.relative_to(tmp), f"({csv_path.stat().st_size} bytes)")
    print("   first two lines:", csv_path.read_text(encoding="utf-8").splitlines()[:2])

    # 2. Read it back: every field comes back as text
    with csv_path.open(newline="", encoding="utf-8") as f:
        loaded = list(csv.DictReader(f))
    print("2. Read", len(loaded), "rows; first row:", loaded[0])

    # 3. Convert and summarise: mean petal length per species
    totals: dict[str, list[float]] = {}
    for r in loaded:
        totals.setdefault(r["species"], []).append(float(r["petal_length"]))
    means = {species: sum(v) / len(v) for species, v in totals.items()}
    print("3. Mean petal length:", {k: round(v, 2) for k, v in means.items()})

    # 4. Save settings and results as JSON, then load them again
    run = {"model": "nearest-mean", "features": ["petal_length"], "means": means}
    json_path = folder / "run.json"
    json_path.write_text(json.dumps(run, indent=2), encoding="utf-8")
    again = json.loads(json_path.read_text(encoding="utf-8"))
    print("4. JSON round trip equal:", again == run)
    print("   keys:", list(again))

    # 5. Find files by pattern, and take paths apart
    print("5. Files under project/:")
    for p in sorted(folder.rglob("*")):
        if p.is_file():
            print(f"   {p.relative_to(folder)!s:<22} stem={p.stem:<12} suffix={p.suffix}")
```

Output:

```text
1. Wrote project/data/iris_sample.csv (145 bytes)
   first two lines: ['sepal_length,petal_length,species', '5.1,1.4,setosa']
2. Read 6 rows; first row: {'sepal_length': '5.1', 'petal_length': '1.4', 'species': 'setosa'}
3. Mean petal length: {'setosa': 1.4, 'versicolor': 4.6, 'virginica': 5.55}
4. JSON round trip equal: True
   keys: ['model', 'features', 'means']
5. Files under project/:
   data/iris_sample.csv   stem=iris_sample  suffix=.csv
   run.json               stem=run          suffix=.json
```

**Reading it.** Line 2 of the output is the point to remember: the numbers went in as floats and came back as the strings `'5.1'` and `'1.4'`, because a CSV file has no types, only text. The script works in a temporary folder that disappears at the end, so it leaves nothing behind. `setdefault(key, [])` returns the list stored under a key, creating an empty one the first time, which groups values in one line. JSON round-trips here because the data uses only the types JSON has: strings, numbers, booleans, `None`, lists and dictionaries. A tuple would come back as a list and a set cannot be written at all.

## [L2] Classes

A *class* bundles data with the functions that work on it; an *object* is one value made from the class. Machine learning libraries are built from a handful of class shapes, and this layer writes a small version of four of them: a settings object, a dataset, a transformer with `fit` and `transform`, and models that share one interface.

### The parts of a class

`class Linear:` starts a definition. `__init__` runs when an object is created and sets its *attributes*, such as `self.w = 0.0`. Every method receives the object itself as its first parameter, by convention called `self`, so `model.step(batch, 0.1)` runs `Linear.step(model, batch, 0.1)`. Each object keeps its own attributes: two `Linear()` models learn separately.

### Dataclasses for settings

`@dataclass` writes the boring parts for you: from the annotated fields it generates `__init__`, a readable `__repr__` and `__eq__`. Two options make it a good home for training settings. `frozen=True` forbids changes after creation, so nothing can alter the learning rate halfway through a run, and `__post_init__` runs after `__init__` to reject bad values at the moment they are made, not halfway through a long run.

### Special methods make objects feel built in

Methods named with double underscores, called *dunder* methods, hook an object into Python's syntax: `len(data)` calls `data.__len__()`, `data[0]` calls `data.__getitem__(0)`, and `print(data)` uses `__repr__`. This is not an exercise in style. PyTorch's `Dataset` is defined by exactly this contract: its documentation says every subclass should override `__getitem__` and may override `__len__`, which the data loader uses to know the size. `TemperatureDataset` below would plug into PyTorch with one changed line, `class TemperatureDataset(torch.utils.data.Dataset):`.

### fit and transform

scikit-learn established a convention that most of the field follows: `fit(data)` learns state from training data and returns the object, and `transform(x)` applies what was learned. `Standardizer` learns a mean and a spread and rescales inputs to mean 0 and spread 1. That one step fixes the conditioning problem of 2.1: the same linear model now trains in 20 passes over the data instead of 10,000 steps.

### One interface, many models

`mse(model, data)` works with any object that has a `predict` method. Python does not check the class, only that the method exists; this is *duck typing*. `Model(Protocol)` writes that expectation down so a type checker can verify it, which the next layer does. The `Constant` model is a *baseline*: it always predicts the average target. Report a baseline next to every model, because an error is only good or bad compared with something.

The last two lines, `if __name__ == "__main__": main()`, run the demonstration only when the file is run directly. When another file imports `ch2_2_classes`, as the next layer's does, it gets the classes without the printing.

```python
"""Chapter 2.2: classes for ML code, a small library in the shape of the big ones."""

from __future__ import annotations

import dataclasses
import random
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import Protocol

Example = tuple[float, float]


@dataclass(frozen=True)
class TrainConfig:
    """Training settings; frozen, so nothing can change them mid-run."""

    learning_rate: float = 0.1
    batch_size: int = 16
    epochs: int = 20
    seed: int = 0

    def __post_init__(self) -> None:
        if not 0 < self.learning_rate < 1:
            raise ValueError(
                f"learning_rate must be in (0, 1), got {self.learning_rate}"
            )
        if self.batch_size < 1:
            raise ValueError(f"batch_size must be at least 1, got {self.batch_size}")


class TemperatureDataset:
    """(celsius, fahrenheit) pairs that behave like a read-only sequence."""

    def __init__(self, n: int, seed: int = 0) -> None:
        rng = random.Random(seed)
        self.celsius = [rng.uniform(-20.0, 40.0) for _ in range(n)]
        self.fahrenheit = [1.8 * c + 32.0 for c in self.celsius]

    def __len__(self) -> int:
        return len(self.celsius)

    def __getitem__(self, i: int) -> Example:
        return self.celsius[i], self.fahrenheit[i]

    def __repr__(self) -> str:
        return f"TemperatureDataset(n={len(self)})"


class Standardizer:
    """Learns a mean and spread with fit(), then rescales with transform()."""

    def __init__(self) -> None:
        self.mean = 0.0
        self.std = 1.0

    def fit(self, xs: Sequence[float]) -> Standardizer:
        self.mean = sum(xs) / len(xs)
        self.std = (sum((x - self.mean) ** 2 for x in xs) / len(xs)) ** 0.5
        return self

    def transform(self, x: float) -> float:
        return (x - self.mean) / self.std


class Model(Protocol):
    """Anything with a predict method counts as a model."""

    def predict(self, x: float) -> float: ...


class Constant:
    """Baseline: always predicts the same number."""

    def __init__(self, value: float) -> None:
        self.value = value

    def predict(self, x: float) -> float:
        return self.value


class Linear:
    """y = w * x + b, trained by mini-batch gradient descent."""

    def __init__(self) -> None:
        self.w = 0.0
        self.b = 0.0

    def predict(self, x: float) -> float:
        return self.w * x + self.b

    def step(self, batch: list[Example], learning_rate: float) -> None:
        n = len(batch)
        grad_w = sum(2 * (self.predict(x) - y) * x for x, y in batch) / n
        grad_b = sum(2 * (self.predict(x) - y) for x, y in batch) / n
        self.w -= learning_rate * grad_w
        self.b -= learning_rate * grad_b


def batches(data: Sequence[Example], size: int, seed: int) -> Iterator[list[Example]]:
    """Yield shuffled mini-batches, one at a time."""
    order = list(range(len(data)))
    random.Random(seed).shuffle(order)
    for start in range(0, len(order), size):
        yield [data[i] for i in order[start : start + size]]


def mse(model: Model, data: Sequence[Example]) -> float:
    return sum((model.predict(x) - y) ** 2 for x, y in data) / len(data)


def main() -> None:
    cfg = TrainConfig()
    print("1.", cfg)
    for bad in ({"learning_rate": 5.0}, {"batch_size": 0}):
        try:
            TrainConfig(**bad)  # type: ignore[arg-type]
        except ValueError as err:
            print("   rejected:", err)
    try:
        cfg.epochs = 3  # type: ignore[misc]
    except dataclasses.FrozenInstanceError as err:
        print("   frozen:", err)

    data = TemperatureDataset(200, seed=cfg.seed)
    c0, f0 = data[0]
    print("2.", data, "| len:", len(data), f"| data[0] = ({c0:.3f}, {f0:.3f})")

    scaler = Standardizer().fit(data.celsius)
    print(f"3. Standardizer: mean {scaler.mean:.3f}, std {scaler.std:.3f}")
    scaled = [(scaler.transform(c), f) for c, f in zip(data.celsius, data.fahrenheit)]

    baseline = Constant(sum(data.fahrenheit) / len(data))
    model = Linear()
    print(f"4. Baseline MSE {mse(baseline, scaled):.3f}")
    for epoch in range(1, cfg.epochs + 1):
        for batch in batches(scaled, cfg.batch_size, seed=cfg.seed + epoch):
            model.step(batch, cfg.learning_rate)
        if epoch in (1, 2, 5, 10, 20):
            print(f"   epoch {epoch:>2}: MSE {mse(model, scaled):.3e}")
    w = model.w / scaler.std
    b = model.b - model.w * scaler.mean / scaler.std
    print(f"5. In Celsius units: F = {w:.4f} * C + {b:.4f}")


if __name__ == "__main__":
    main()
```

Output:

```text
1. TrainConfig(learning_rate=0.1, batch_size=16, epochs=20, seed=0)
   rejected: learning_rate must be in (0, 1), got 5.0
   rejected: batch_size must be at least 1, got 0
   frozen: cannot assign to field 'epochs'
2. TemperatureDataset(n=200) | len: 200 | data[0] = (30.665, 87.198)
3. Standardizer: mean 11.218, std 16.932
4. Baseline MSE 928.893
   epoch  1: MSE 1.017e+01
   epoch  2: MSE 2.873e-02
   epoch  5: MSE 5.955e-10
   epoch 10: MSE 9.989e-23
   epoch 20: MSE 5.983e-29
5. In Celsius units: F = 1.8000 * C + 32.0000
```

**Reading it.** The dataclass printed itself with no `__repr__` written by hand, rejected both bad settings when they were created, and refused a change after creation. With standardized inputs, 200 examples in batches of 16 make 13 steps per pass, so the model reached an error of 6 × 10⁻²⁹ after 260 steps at a learning rate of 0.1, a rate that would have diverged instantly on the raw inputs of 2.1. The baseline's error, 928.893, is the variance of the targets: a model that cannot beat it has learned nothing. The last line converts the weights back to Celsius units, F = 1.8000 × C + 32.0000, because a model trained on transformed inputs must always be used, and explained, together with its transform.

## [L2] Type hints

A *type hint* states what kind of value a name should hold: `def scale(values: list[float], factor: float) -> list[float]` says the function takes a list of floats and a float and gives back a list of floats. Python itself ignores hints when the program runs. A separate tool, a *type checker*, reads them and reports code that breaks them before anything runs. mypy is the reference checker and the one used in this series; Pyright, and two much faster checkers written in Rust, Meta's Pyrefly (version 1.0 in May 2026) and Astral's ty (still in beta), read the same annotations ([comparison](https://pydevtools.com/handbook/explanation/ty-vs-pyrefly/)).

| Hint | Means | Example from this chapter |
| --- | --- | --- |
| `list[float]`, `dict[str, int]` | A container and the type of what it holds | `counts: dict[str, int] = {}` |
| `tuple[float, float]` | A fixed-length record | `Example = tuple[float, float]`, a named alias |
| `X \| None` | An `X`, or `None` | `def get(key: str) -> float \| None` |
| `Sequence[T]`, `Iterator[T]` | Anything indexable, anything you can loop over once | `batches(...) -> Iterator[list[Example]]` |
| `Callable[[A], R]` | A function from `A` to `R` | `peak_kib(work: Callable[[], object])` |
| `Protocol` | Any class with these methods | `class Model(Protocol): def predict(...)` |

The file below imports the classes from the previous layer and makes four mistakes that are easy to make in real code:

```python
"""Chapter 2.2: four bugs that mypy reports before the code ever runs."""

from ch2_2_classes import Linear, TrainConfig


def mean(values: list[float]) -> float:
    if not values:
        return None  # bug 1: the annotation promises a float
    return sum(values) / len(values)


def scale(values: list[float], factor: float) -> list[float]:
    return [v * factor for v in values]


config = TrainConfig(learning_rate="0.01")  # bug 2: text, not a number
doubled = scale([1.0, 2.0], "2")  # bug 3: text again
model = Linear()
model.step([(1.0, 2.0)], config.learning_rate)
print(model.predcit(3.0))  # bug 4: misspelled method
```

`mypy ch2_2_typing_bugs.py` reports all four, with line numbers, without running anything:

```text
ch2_2_typing_bugs.py:8: error: Incompatible return value type (got "None", expected "float")  [return-value]
ch2_2_typing_bugs.py:16: error: Argument "learning_rate" to "TrainConfig" has incompatible type "str"; expected "float"  [arg-type]
ch2_2_typing_bugs.py:17: error: Argument 2 to "scale" has incompatible type "str"; expected "float"  [arg-type]
ch2_2_typing_bugs.py:20: error: "Linear" has no attribute "predcit"; maybe "predict"?  [attr-defined]
Found 4 errors in 1 file (checked 1 source file)
```

Running the file with Python instead stops at the first bug it happens to reach:

```text
Traceback (most recent call last):
  File "/home/claude/part2/python/ch2_2_typing_bugs.py", line 16, in <module>
    config = TrainConfig(learning_rate="0.01")  # bug 2: text, not a number
  File "<string>", line 7, in __init__
  File "/home/claude/part2/python/ch2_2_classes.py", line 24, in __post_init__
    if not 0 < self.learning_rate < 1:
           ^^^^^^^^^^^^^^^^^^^^^^^^^^
TypeError: '<' not supported between instances of 'int' and 'str'
```

**Reading it.** mypy found four bugs in one pass; Python found one, and only because `__post_init__` happened to compare the learning rate with numbers. Without that check, the string `"0.01"` would have travelled into training and failed somewhere far from its cause. Bug 1 would never show in a test that does not call `mean([])`, and bug 4 would surface only when that line finally runs, perhaps after an hour of training. The `File "<string>", line 7, in __init__` frame is the `__init__` that `@dataclass` generated, which is why it has no file.

Three habits make hints pay off. Annotate function signatures first, because that is where values cross from one part of a program to another. Run the checker on every change, which 2.11 automates. And remember what hints do not say: `list[float]` says nothing about length, and a NumPy array's hint says nothing about its shape, so shape bugs, the most common bugs in ML code, still need tests and assertions.

## [L2] Iterators and generators

A `for` loop asks its collection for an *iterator*, an object that hands out one item each time `next()` is called and raises `StopIteration` when it runs out. A *generator* is the easiest way to write one: a function that uses `yield` instead of `return`. Each `yield` hands out a value and pauses the function until the next value is wanted, so a generator holds only its current position, never the whole sequence. A generator expression, `(x * x for x in data)`, is the same thing written like a comprehension with round brackets.

This is how training data is fed to a model. A dataset of a billion tokens does not fit in memory as a list, but a generator can read, clean and batch it one piece at a time, which is what the `batches` function in the Classes layer does and what PyTorch's iterable datasets are built on.

```python
"""Chapter 2.2: generators hand out values one at a time, so memory stays flat."""

import time
import tracemalloc
from collections.abc import Callable, Iterable, Iterator
from itertools import islice


def peak_kib(work: Callable[[], object]) -> float:
    """Peak memory allocated while `work` runs, in KiB."""
    tracemalloc.start()
    work()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak / 1024


def seconds(work: Callable[[], object]) -> float:
    start = time.perf_counter()
    work()
    return time.perf_counter() - start


# 1. A generator does nothing until asked, and can be used only once
squares = (x * x for x in range(4))
print(
    "1. first value:",
    next(squares),
    "| the rest:",
    list(squares),
    "| again:",
    list(squares),
)

# 2. Same sum, two ways: build a list first, or stream through a generator
n = 5_000_000


def as_list() -> int:
    return sum([x * x for x in range(n)])


def as_gen() -> int:
    return sum(x * x for x in range(n))


print(f"2. sum of squares below {n:,}: equal = {as_list() == as_gen()}")
print(
    f"   list comprehension: peak {peak_kib(as_list):9,.0f} KiB, {seconds(as_list):.2f} s"
)
print(
    f"   generator         : peak {peak_kib(as_gen):9,.0f} KiB, {seconds(as_gen):.2f} s"
)


# 3. A pipeline of generators: read -> parse -> filter -> batch
def read_lines(count: int) -> Iterator[str]:
    """Stands in for a large file read line by line."""
    for i in range(count):
        yield f"{i},{(i * 37) % 101 / 10:.1f}\n"


def parse(lines: Iterable[str]) -> Iterator[tuple[int, float]]:
    for line in lines:
        key, value = line.rstrip("\n").split(",")
        yield int(key), float(value)


def keep_above(
    rows: Iterable[tuple[int, float]], threshold: float
) -> Iterator[tuple[int, float]]:
    return (row for row in rows if row[1] > threshold)


def batched(
    rows: Iterable[tuple[int, float]], size: int
) -> Iterator[list[tuple[int, float]]]:
    it = iter(rows)
    while batch := list(islice(it, size)):
        yield batch


def run_pipeline() -> tuple[int, int, float]:
    n_batches = n_rows = 0
    total = 0.0
    for batch in batched(keep_above(parse(read_lines(1_000_000)), 5.0), 4096):
        n_batches += 1
        n_rows += len(batch)
        total += sum(value for _, value in batch)
    return n_batches, n_rows, total / n_rows


n_batches, n_rows, mean_value = run_pipeline()
print(f"3. pipeline over 1,000,000 lines: {n_rows:,} rows kept in {n_batches} batches")
print(f"   mean kept value {mean_value:.4f}, peak {peak_kib(run_pipeline):,.0f} KiB")
```

Output:

```text
1. first value: 0 | the rest: [1, 4, 9] | again: []
2. sum of squares below 5,000,000: equal = True
   list comprehension: peak   199,164 KiB, 0.28 s
   generator         : peak         0 KiB, 0.20 s
3. pipeline over 1,000,000 lines: 495,049 rows kept in 121 batches
   mean kept value 7.5500, peak 1,031 KiB
```

**Reading it.** Line 1 shows the trap that catches everyone once: a generator is used up by one pass, so the second `list(squares)` is empty, with no error. If you need to loop twice, make a list or call the generator function again. Line 2 is the payoff. Building the list of five million squares first needs about 195 MiB, around 40 bytes per number once the list's pointers and the number objects are counted, while the generator version peaks below 1 KiB and gives the same sum. Over four runs it was also faster, 0.20 to 0.22 s against 0.26 to 0.30 s, because it never allocates the list. The pipeline in section 3 chains four stages, and each line flows through all four before the next is read, so a million lines are processed in about 1 MiB; only one batch of 4,096 rows exists at a time. `batched` uses the `:=` operator, which assigns and tests in one step: the loop ends when `islice` returns an empty batch. Python 3.12 added a ready-made `itertools.batched` that yields tuples.

## [L2] Environments

A project depends on other people's packages, and those packages change. Code written against NumPy 2.5.3, the version this series was first tested with, may not run on the 2.5.5 it uses now, let alone on whatever comes out next year. An *environment* gives each project its own folder of installed packages, and a *lock file* records the exact version of every one, so that the project can be rebuilt identically on another machine or a year later.

### The tools

| Tool | What it does | Typical commands |
| --- | --- | --- |
| `venv` | Built into Python; creates an isolated folder with its own `python` and `site-packages` | `python3 -m venv .venv`, then `source .venv/bin/activate` (Windows: `.venv\Scripts\activate`) |
| `pip` | Installs packages from PyPI into the active environment | `pip install numpy`, `pip freeze > requirements.txt` |
| `uv` | One fast tool, written in Rust, that installs Python itself, creates environments, resolves and locks dependencies, and runs commands inside the project | `uv init`, `uv add numpy`, `uv run`, `uv sync --locked` |
| `conda` | Environments that also hold non-Python libraries such as CUDA or MKL | `conda create -n ml python=3.15` |

This series uses uv, with venv and pip as the fallback that every Python installation has. On the test machine, with caches turned off, installing NumPy and pandas into a fresh environment took pip 1.6 to 4.2 s and uv 0.68 to 1.11 s over four runs each (pip 26.3, uv 0.13.13); the difference grows with the size of the dependency tree, and so does the time it saves on every rebuild in continuous integration.

### A locked project in six commands

The script `ch2_2_env.sh` builds a project from nothing in a temporary folder and prints each command before its output:

```text
$ uv init --quiet --app --no-readme tempfit

$ uv add --quiet "numpy>=2.5"

$ cat pyproject.toml
[project]
name = "tempfit"
version = "0.1.0"
description = "Add your description here"
requires-python = ">=3.15"
dependencies = [
    "numpy>=2.5",
]

[project.scripts]
tempfit = "tempfit:main"

[build-system]
requires = ["uv_build>=0.13.13,<0.14.0"]
build-backend = "uv_build"

$ ls -A
.git
.gitignore
.python-version
.venv
pyproject.toml
src
uv.lock

$ head -8 uv.lock
version = 1
revision = 5
requires-python = ">=3.15"

[[package]]
name = "numpy"
version = "2.5.5"
source = { registry = "https://pypi.org/simple" }

$ uv run python -c "import numpy, sys; print(sys.version.split()[0], numpy.__version__)"
3.15.2 2.5.5

$ uv sync --locked
Resolved 2 packages in 0.92ms
Checked 2 packages in 0.08ms

$ uv export --quiet --no-hashes --format requirements-txt
# This file was autogenerated by uv via the following command:
#    uv export --no-hashes --format requirements-txt
-e .
numpy==2.5.5
    # via tempfit
```

**Reading it.** Two files carry the project's environment, and both belong in version control. `pyproject.toml` states what the project *needs*: `numpy>=2.5`, any version from 2.5 up. `uv.lock` records what was actually *chosen*, NumPy 2.5.5, with the download address and a hash of every file, so a later install either gets those exact bytes or fails loudly. `.python-version` pins the interpreter, and uv picked 3.15.2, the newest stable Python it had installed. `uv run` executes a command inside the project's environment without activating anything, and `uv sync --locked` rebuilds the environment from the lock file and refuses to proceed if `pyproject.toml` and `uv.lock` disagree, which is the check to run in continuous integration. The `.venv` folder itself is disposable and stays out of version control: delete it and `uv sync` recreates it in seconds.

Since uv 0.12, `uv init` also makes every new project a package: the code goes in `src/tempfit/`, `[build-system]` names uv's own build backend, `uv_build`, and `[project.scripts]` turns `tempfit` into a command. `uv sync` therefore installs the project itself into its environment, which is the `-e .` line in the export. On a machine where Git knows your name, uv also adds an `authors` entry.

The export at the end produces a pinned `requirements.txt` for tools that only understand pip. Since 2025 there is also a standard lock format that any installer can read, `pylock.toml` ([PEP 751](https://peps.python.org/pep-0751/)), which `uv export --format pylock.toml` writes.

## [L2] Notebooks

A Jupyter notebook is a document of *cells*: code cells that you run one at a time, each followed by its output, mixed with text cells. A live Python process, the *kernel*, keeps every name defined so far, so you can load data once and then try ten plots without reloading. That makes notebooks the right tool for exploring a dataset, checking a model's errors by eye and presenting results with their charts. Google Colab and Kaggle run the same format in the browser with no installation.

The same feature is the danger. The kernel remembers what you *ran*, in the order you ran it, not what the notebook now *shows*. Suppose a cell holds `prices = prices * 1.2` to add tax. Run it twice by accident and every price is 1.44 times the original, though the notebook shows the line once. Delete a cell that defined `scaler` and later cells keep working until the kernel restarts, then fail. The small numbers beside each cell, such as `[7]`, record the order of execution; a notebook whose numbers are not 1, 2, 3 from top to bottom was not run as it reads.

This is not a rare problem. Pimentel and colleagues re-executed notebooks taken from GitHub: of 863,878 attempted runs, only 24.11% finished without an error and only 4.03% produced the same results as the saved outputs ([Empirical Software Engineering, 2021](https://link.springer.com/10.1007/s10664-021-09961-9)). The authors note that their single, shared execution environment probably made these figures look worse than they are, but the direction is clear.

Four habits keep notebooks honest:

1. **Restart and run all** before trusting a result or sharing the notebook. If it fails, the result was produced by state that no longer exists.
2. **Move reusable code into `.py` modules** and import it. A notebook should call `train(config)`, not contain it, so the same code runs in tests and production. In Jupyter, `%load_ext autoreload` and `%autoreload 2` reload an edited module without restarting.
3. **Pin the environment** as in the previous layer; a notebook is only reproducible together with its lock file.
4. **Set seeds and record versions** at the top, so a rerun can be compared with the saved outputs.

Newer notebook tools remove the hidden-state problem by design. [marimo](https://marimo.io/), for example, is reactive: running a cell re-runs every cell that depends on it, and notebooks are stored as plain `.py` files that work with Git and can run as scripts. This series keeps its code in scripts and modules, which is why every listing can be run with one command.

## [L3] Packaging

Code that lives in one folder and is run with `python3 script.py` works for one person. As soon as a second project, a colleague or a production server needs it, it should be a *package*: a folder of modules with a `pyproject.toml` that names it, versions it and lists its dependencies, built into a file that any environment can install. The `tinyfit` package below fits a least-squares line (Part I 1.3) and exposes it both as a function and as a command.

![One source tree builds two files; the wheel installs anywhere. The packaging flow that ch2_2_package.sh runs](images/02-2-one-source-tree-builds-two-files.png)

*The packaging flow that ch2\_2\_package.sh runs*

The layout puts the code under `src/`. With the code one level down, a test cannot import the package by accident from the project folder; it has to go through the installed package (uv installs the project itself in editable mode), so a file left out of the package or a mistake in pyproject.toml shows up in the tests rather than on a user's machine. The empty file `py.typed` tells type checkers that the package ships type hints.

```toml
[project]
name = "tinyfit"
version = "0.1.0"
description = "Fit a straight line by least squares, from Python or the command line"
readme = "README.md"
requires-python = ">=3.11"
dependencies = []

[project.scripts]
tinyfit = "tinyfit.cli:main"

[dependency-groups]
dev = ["pytest>=8"]

[build-system]
requires = ["uv_build>=0.13.13,<0.14.0"]
build-backend = "uv_build"
```

`src/tinyfit/fit.py` holds the one function, and checks its inputs before using them:

```python
"""The least-squares line through a set of points (Part I, 1.3)."""

from collections.abc import Sequence


def fit_line(xs: Sequence[float], ys: Sequence[float]) -> tuple[float, float]:
    """Return (w, b) minimising the squared error of y = w * x + b."""
    if len(xs) != len(ys):
        raise ValueError(f"got {len(xs)} x values but {len(ys)} y values")
    if len(xs) < 2:
        raise ValueError("need at least two points to fit a line")
    n = len(xs)
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    sxx = sum((x - mean_x) ** 2 for x in xs)
    if sxx == 0:
        raise ValueError("all x values are equal, so the slope is undefined")
    sxy = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    w = sxy / sxx
    return w, mean_y - w * mean_x
```

`src/tinyfit/cli.py` turns command-line text into a call, and turns a `ValueError` into a usage message rather than a traceback:

```python
"""Command-line entry point: tinyfit X,Y X,Y ..."""

import argparse

from tinyfit import __version__
from tinyfit.fit import fit_line


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="tinyfit", description="Fit y = w * x + b.")
    parser.add_argument("points", nargs="+", help="points written as x,y")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    try:
        pairs = [tuple(float(v) for v in p.split(",")) for p in args.points]
        w, b = fit_line([p[0] for p in pairs], [p[1] for p in pairs])
    except (ValueError, IndexError) as err:
        parser.error(str(err))  # prints usage and the message, exits with code 2
    print(f"y = {w:.4f} * x + {b:.4f}")
```

`src/tinyfit/__init__.py` re-exports `fit_line` and sets `__version__ = "0.1.0"`, and `tests/test_fit.py` holds three pytest tests: an exact line is recovered, one point is rejected, and points that all share one x value are rejected. The script `ch2_2_package.sh` copies the package to a temporary folder, builds it, tests it, installs the wheel into a brand-new environment and runs it:

```text
$ find . -type f | sort
./README.md
./pyproject.toml
./src/tinyfit/__init__.py
./src/tinyfit/cli.py
./src/tinyfit/fit.py
./src/tinyfit/py.typed
./tests/test_fit.py

$ uv build --quiet && ls dist
tinyfit-0.1.0-py3-none-any.whl
tinyfit-0.1.0.tar.gz

$ python3 -m zipfile -l dist/tinyfit-0.1.0-py3-none-any.whl
File Name                                             Modified             Size
tinyfit/                                       1980-01-01 00:00:00            0
tinyfit/__init__.py                            1980-01-01 00:00:00          122
tinyfit/cli.py                                 1980-01-01 00:00:00          781
tinyfit/fit.py                                 1980-01-01 00:00:00          772
tinyfit/py.typed                               1980-01-01 00:00:00            0
tinyfit-0.1.0.dist-info/                       1980-01-01 00:00:00            0
tinyfit-0.1.0.dist-info/WHEEL                  1980-01-01 00:00:00           81
tinyfit-0.1.0.dist-info/entry_points.txt       1980-01-01 00:00:00           46
tinyfit-0.1.0.dist-info/METADATA               1980-01-01 00:00:00          301
tinyfit-0.1.0.dist-info/RECORD                 1980-01-01 00:00:00          585

$ uv build --quiet --wheel --out-dir dist2 && sha256sum dist/*.whl dist2/*.whl | cut -c1-16
6581e07afb9f02cb
6581e07afb9f02cb

$ uv run --quiet --group dev pytest -q
...                                                                      [100%]
3 passed in 0.01s

$ uv venv --quiet fresh && VIRTUAL_ENV=fresh uv pip install --quiet tinyfit/dist/tinyfit-0.1.0-py3-none-any.whl

$ fresh/bin/tinyfit 0,32 100,212 37,98.6
y = 1.8000 * x + 32.0000

$ fresh/bin/python -c "import tinyfit; print(tinyfit.__version__, tinyfit.fit_line([0, 1], [1, 3]))"
0.1.0 (2.0, 1.0)

$ fresh/bin/tinyfit 5,1 || echo "exit code $?"
usage: tinyfit [-h] [--version] points [points ...]
tinyfit: error: need at least two points to fit a line
exit code 2
```

**Reading it.** The build produced two files. The *wheel* is a zip archive whose name says what it fits: `py3` for any Python 3, `none` for no compiled code, `any` for any operating system. Installing it is a copy, with no build step, which is why wheels are what PyPI serves. The `.tar.gz` *source distribution* holds the source and must be built again by whoever installs it. Packages with compiled parts, such as NumPy or the Rust extensions of 2.10, publish a separate wheel for each platform, with tags such as `cp315-cp315-manylinux_2_28_x86_64`, and the source distribution is the fallback.

The wheel's `dist-info` folder carries the metadata: `entry_points.txt` is where `[project.scripts]` went, and the installer used it to create the `tinyfit` command in the new environment's `bin/`. The timestamps of 1 January 1980 are deliberate; uv's backend fixes them so that the same source builds a byte-identical wheel; building the wheel a second time, the script's fourth command, gives the same SHA-256 hash. The tests ran before the install, through `uv run --group dev`, which adds pytest only for development. The last command shows the error handling working: bad input gets a one-line message and exit code 2, the convention for wrong usage, instead of a traceback.

Publishing to PyPI is one more command, `uv publish`, with an API token or a trusted publisher set up in the PyPI account. For code shared only inside a team, installing straight from Git works as well: `uv add git+https://github.com/<org>/tinyfit`.

## [L3] How Python runs your code

Three facts about the standard interpreter, CPython, explain most of Python's performance in machine learning work: what a value costs, when memory is freed, and why threads seldom make Python code faster.

**Every value is a full object.** The integer 1 is not 8 bytes in a register; it is an object in memory with a type pointer, a reference count and the value, 28 bytes in all, and a float takes 24. A Python list of a million floats is a million separate objects plus an array of pointers to them. A NumPy array stores the same numbers as 8 raw bytes each, side by side, which is most of what 2.3 is about.

**Memory is freed by reference counting.** Every object counts the references to it. `y = x` adds one, `del y` removes it, and when the count reaches zero the memory is freed at once. Counting cannot free a group of objects that refer to each other, such as a list that contains itself, so a separate *cyclic garbage collector* runs from time to time to find such groups; `gc.collect()` runs it on demand.

**One thread runs Python at a time.** Reference counts change constantly, and two threads updating the same count at once would corrupt it. The standard build protects them with the *global interpreter lock*, the GIL: only the thread holding it runs Python bytecode. Threads still help when the work is waiting, because a thread that sleeps or waits for a disk, a network or a database releases the lock. Compiled libraries such as NumPy and PyTorch also release it inside their heavy loops. For pure-Python computation, the classic answer is processes: each has its own interpreter and its own GIL, at the cost of starting it and copying data to it. This is why PyTorch's `DataLoader` with `num_workers > 0` starts worker processes for data loading.

Since Python 3.13 there is also a *free-threaded* build with no GIL ([PEP 703](https://peps.python.org/pep-0703/)), and Python 3.14 made it officially supported, though still as a separate interpreter, `python3.15t` when installed with uv. The script measures all of this:

```python
"""Chapter 2.2: what the interpreter does underneath, measured."""

import gc
import sys
import sysconfig
import time
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor


def count_primes(limit: int) -> int:
    """Deliberately slow pure-Python work: count primes below `limit`."""
    count = 0
    for n in range(2, limit):
        d = 2
        while d * d <= n:
            if n % d == 0:
                break
            d += 1
        else:
            count += 1
    return count


def wait(seconds: float) -> float:
    """Stands in for I/O: reading a file, a network call, a database query."""
    time.sleep(seconds)
    return seconds


def timed(work: Callable[[], object], repeats: int = 3) -> tuple[object, float]:
    """Run `work` several times; return its result and the best time."""
    best = float("inf")
    result: object = None
    for _ in range(repeats):
        start = time.perf_counter()
        result = work()
        best = min(best, time.perf_counter() - start)
    return result, best


def main() -> None:
    free_threaded = bool(sysconfig.get_config_var("Py_GIL_DISABLED"))
    gil = getattr(sys, "_is_gil_enabled", lambda: True)()
    print(
        f"Python {sys.version.split()[0]}, free-threaded build: {free_threaded}, GIL on: {gil}"
    )

    # 1. Every value is an object with a type, an identity and a reference count
    x = [1.5, 2.5]
    before = sys.getrefcount(x)
    y = x
    added = sys.getrefcount(x) - before
    print("1. sizes in bytes: int", sys.getsizeof(1), "float", sys.getsizeof(1.5))
    print("   x is y:", x is y, "| references added by `y = x`:", added)
    del y
    print("   change after `del y`:", sys.getrefcount(x) - before)

    # 2. Reference cycles need the garbage collector
    a: list[object] = []
    a.append(a)  # the list refers to itself
    del a
    print("2. objects freed by gc.collect():", gc.collect())

    # 3. CPU-bound work: four equal jobs, run four ways
    jobs = [150_000] * 4
    count_primes(10_000)  # warm up, so the first timing is not penalised
    expected, t_serial = timed(lambda: [count_primes(n) for n in jobs])
    with ThreadPoolExecutor(max_workers=2) as pool:
        got_t, t_threads = timed(lambda: list(pool.map(count_primes, jobs)))
    with ProcessPoolExecutor(max_workers=2) as procs:
        got_p, t_procs = timed(lambda: list(procs.map(count_primes, jobs)))
    assert got_t == expected and got_p == expected
    print(
        f"3. CPU-bound, 4 jobs, best of 3: serial {t_serial:.2f} s | 2 threads {t_threads:.2f} s | 2 processes {t_procs:.2f} s"
    )

    # 4. I/O-bound work: threads overlap the waiting
    waits = [0.2] * 4
    _, t_wait_serial = timed(lambda: [wait(s) for s in waits], repeats=1)
    with ThreadPoolExecutor(max_workers=4) as pool:
        _, t_wait_threads = timed(lambda: list(pool.map(wait, waits)), repeats=1)
    print(
        f"4. I/O-bound, 4 waits of 0.2 s: serial {t_wait_serial:.2f} s | 4 threads {t_wait_threads:.2f} s"
    )


if __name__ == "__main__":
    main()
```

Output on the standard Python 3.15 build, then on the free-threaded 3.15 build, on the two-core test machine:

```text
Python 3.15.2, free-threaded build: False, GIL on: True
1. sizes in bytes: int 28 float 24
   x is y: True | references added by `y = x`: 1
   change after `del y`: 0
2. objects freed by gc.collect(): 16
3. CPU-bound, 4 jobs, best of 3: serial 0.54 s | 2 threads 0.55 s | 2 processes 0.27 s
4. I/O-bound, 4 waits of 0.2 s: serial 0.80 s | 4 threads 0.20 s
```

```text
Python 3.15.2, free-threaded build: True, GIL on: False
1. sizes in bytes: int 44 float 40
   x is y: True | references added by `y = x`: 1
   change after `del y`: 0
2. objects freed by gc.collect(): 353
3. CPU-bound, 4 jobs, best of 3: serial 0.59 s | 2 threads 0.31 s | 2 processes 0.30 s
4. I/O-bound, 4 waits of 0.2 s: serial 0.80 s | 4 threads 0.20 s
```

**Reading it.** With the GIL, two threads were no faster than one on CPU-bound work: over four runs, 0.55 to 0.71 s against 0.54 to 0.57 s serial, the small loss being the cost of passing the lock back and forth. Two processes halved the time, 0.27 to 0.33 s, because each ran on its own core with its own GIL. On the free-threaded build, two threads matched two processes (0.30 to 0.35 s against 0.30 to 0.36 s) without starting a second interpreter or copying any data. Waiting is different in both builds: four 0.2 s waits took 0.80 s in a row and 0.20 s on four threads, because waiting needs no lock.

The free-threaded build has costs that the output also shows. Each object carries extra fields for thread-safe reference counting, so an int grows from 28 to 44 bytes. Code on a single thread runs a little slower: on the pyperformance benchmarks the [free-threading guide](https://docs.python.org/3/howto/free-threading-python.html) puts the average penalty between about 1% on macOS with Apple silicon and 8% on x86-64 Linux, and here the serial run took 0.59 to 0.60 s against 0.54 to 0.57 s on the standard build, 4 to 11% slower. Both interpreters are uv's builds of Python 3.15.2 made with the same compiler, so that gap belongs to the build, not to the version. The garbage collector also works differently, which is why `gc.collect()` reports 353 objects rather than 16. And a compiled extension that has not declared itself safe without the GIL switches the lock back on when imported, with a warning, so the build helps only when every library in the process supports it (same guide).

## Summary

- Choose a container by what you will ask of it: a list for order, a tuple for fixed records, a dict for lookup by key, a set for membership. Membership in a list scans every item; in a set or dict it takes about the same time at any size.
- CSV files hold only text: convert every field you read. Name files with `pathlib`, open them with `with`, and state `encoding="utf-8"`.
- Classes give ML code its standard shapes: frozen dataclasses for settings, `__len__` and `__getitem__` for datasets, `fit` and `transform` for preprocessing, and a shared `predict` method for models. Always report a baseline.
- Type hints cost nothing at run time and let mypy find whole classes of bugs before the code runs; they do not check shapes.
- Generators produce one item at a time, so a pipeline of them streams data of any size in constant memory. A generator is used up after one pass.
- An environment plus a lock file makes a project rebuildable: `pyproject.toml` says what it needs, `uv.lock` records what was chosen, `uv sync --locked` rebuilds it exactly.
- Notebooks are for exploration and presentation; restart and run all before trusting one, and keep reusable code in modules.
- A package is a `src/` layout plus `pyproject.toml`, built into a wheel that installs by copying.
- In standard CPython only one thread runs Python at a time. Threads help with waiting and with libraries that release the GIL; processes, or the free-threaded build, help with pure-Python computation.

## Cheat sheet

| Task | Python |
| --- | --- |
| Fast membership test | `seen = set(items)`, then `x in seen` |
| Remove duplicates, keep order | `list(dict.fromkeys(items))` |
| Count things | `collections.Counter(items).most_common(5)` |
| Group values by key | `groups.setdefault(key, []).append(value)` |
| Read a CSV as dicts | `csv.DictReader(path.open(newline="", encoding="utf-8"))` |
| Save and load settings | `path.write_text(json.dumps(d, indent=2))`, `json.loads(path.read_text())` |
| Validated, unchangeable settings | `@dataclass(frozen=True)` plus `__post_init__` |
| Make an object work with `len` and `[]` | define `__len__` and `__getitem__` |
| Type-check a project | `mypy src tests` |
| Stream values | `def gen(): ... yield value`, or `(f(x) for x in xs)` |
| New project with a lock file | `uv init`, `uv add numpy`, `uv run python main.py` |
| Rebuild an environment exactly | `uv sync --locked` |
| Build and publish a package | `uv build`, `uv publish` |
| Run work in parallel | `concurrent.futures.ThreadPoolExecutor` for waiting, `ProcessPoolExecutor` for computing |
| Is the GIL on? | `sys._is_gil_enabled()` |

## Exercises

1. **L1.** Remove the duplicates from `["the", "cat", "the", "mat", "cat", "on"]` while keeping the words in the order they first appear. Why does `set(...)` not do the job?
2. **L1.** Predict what `json.loads(json.dumps({"shape": (150, 4)}))` returns, and what `json.dumps({"labels": {"cat", "dog"}})` does. Then run both.
3. **L2.** `Standardizer.transform` happily runs before `fit`, using a mean of 0 and a spread of 1. Change the class so that calling `transform` first raises an error with a clear message.
4. **L2.** A training loop does `loader = batches(data, 4)` once and then runs `for batch in loader:` in each of two epochs. How many batches does the second epoch see, and how do you fix it?
5. **L2.** What does mypy report for `def double(x: int) -> str: return x * 2`? Would Python itself complain when the function runs?
6. **L3.** The tinyfit wheel is named `py3-none-any`. What would the three tags look like for a package with a compiled Rust extension, as in 2.10, and why does such a package publish many wheels?
7. **L3.** A data pipeline spends 70% of its time in pure-Python parsing and 30% in NumPy calls that release the GIL. On two cores and the standard build, what speed-up can two threads give at best, and what would two processes or the free-threaded build give?

**Answer sketches.** Each printed result below comes from `ch2_2_exercise_check.py`.

1. `list(dict.fromkeys(words))` gives `['the', 'cat', 'mat', 'on']`, because dictionaries keep insertion order and keys are unique. A set also removes duplicates, but it has no order, so the words could come back in any arrangement.
2. The tuple comes back as a list, `{'shape': [150, 4]}`, because JSON has no tuples. The set raises `TypeError: Object of type set is not JSON serializable`; convert it with `sorted(labels)` first.
3. Set `self.fitted = False` in `__init__`, set it to `True` at the end of `fit`, and start `transform` with `if not self.fitted: raise RuntimeError("call fit() before transform()")`. The check script's subclass raises that message before `fit` and returns 1.0 for `transform(3.0)` after fitting on `[1.0, 3.0]`.
4. The first epoch sees 3 batches of the 10 items and the second sees 0, with no error, because the generator object is exhausted. Call `batches(data, 4)` inside the epoch loop so each epoch gets a fresh generator; the check script then counts 3 and 3.
5. mypy reports `Incompatible return value type (got "int", expected "str")`. Python runs it without complaint and returns an `int`, because hints are not checked at run time; the mistake would surface wherever a caller treats the result as text.
6. The tags become the Python version, the ABI and the platform, for example `cp315-cp315-manylinux_2_28_x86_64`; PyO3 can also target the stable ABI, `abi3`, so one wheel serves several Python versions. Compiled code runs only on the processor and operating system it was built for, so the package publishes one wheel per platform it supports, plus a source distribution for the rest.
7. Only the NumPy part can run on both cores at once, so the time drops to 0.7 + 0.3 / 2 = 0.85 of serial, a speed-up of 1.18. Two processes, or threads on the free-threaded build, can split all of the work and approach 2, minus the cost of starting processes and copying data between them.

## Interview questions

**L1. When would you use a tuple, a list, a set and a dict?** A tuple for a fixed record that should not change, such as a shape or a key; a list for an ordered sequence that grows; a set for fast membership tests and deduplication; a dict for lookup by key. The deciding question is how the data will be accessed, by position, by value or by key.

**L2. What is the difference between an iterable and an iterator?** An iterable can produce an iterator when asked, through `iter()`; a list is iterable and can be looped over any number of times. An iterator produces values with `next()` and is consumed as it goes; a generator is an iterator, so looping over it a second time yields nothing.

**L2. Why write `if __name__ == "__main__":`?** Python sets `__name__` to `"__main__"` only for the file that was run directly. Code under the check runs when the file is executed as a script but not when it is imported, so the same file can be both a script and a library, and importing it in a test has no side effects.

**L2. How do you make a Python project reproducible?** Pin everything that can change: the interpreter version, every direct and indirect dependency in a lock file with hashes, and random seeds. Rebuild with a locked install such as `uv sync --locked` in continuous integration so that drift fails loudly. For system libraries such as CUDA, add a container image.

**L3. What is the GIL, and when do threads speed up Python code?** In standard CPython, the global interpreter lock lets one thread run Python bytecode at a time, which keeps reference counting safe. Threads still help when work waits on I/O, or when it runs inside libraries such as NumPy that release the lock; pure-Python computation needs processes. Python 3.13 added a free-threaded build without the GIL and 3.14 made it officially supported, at the cost of larger objects, slightly slower single-threaded code, and the need for every compiled extension to support it.

**L3. Why put a package's code under `src/`?** With a flat layout, running tests from the project folder imports the local source directly, so a module left out of the build, or a broken `pyproject.toml`, goes unnoticed until a user installs the package. With `src/`, the code is importable only through an install, so the tests exercise the package as it will be shipped.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L2 | [Fluent Python, 2nd edition](https://oreilly.com/library/view/fluent-python-2nd/9781492056348), Luciano Ramalho | The standard book on idiomatic Python; its first chapter on special methods is the Classes layer of this chapter in depth |
| L2 | [Type hints cheat sheet](https://mypy.readthedocs.io/en/stable/cheat_sheet_py3.html), mypy documentation | Every common annotation on one page |
| L2 | [uv documentation](https://docs.astral.sh/uv/) | Projects, lock files, Python versions and tools, all with the one program used in this series |
| L2–L3 | [Understanding and improving the quality and reproducibility of Jupyter notebooks](https://link.springer.com/10.1007/s10664-021-09961-9), Pimentel et al. | The large study behind the Notebooks layer, with the practices that separated reproducible notebooks from the rest |
| L3 | [Packaging Python Projects](https://packaging.python.org/en/latest/tutorials/packaging-projects/), Python Packaging User Guide | The official tutorial: src layout, `pyproject.toml`, building and uploading to TestPyPI |
| L3 | [Python support for free threading](https://docs.python.org/3/howto/free-threading-python.html) | How to install and check the free-threaded build, and what changes for extensions |

---

[Contents](../README.md) · [Part II](README.md) · [← 2.1 Programming from zero](01-programming-from-zero.md) · [2.3 NumPy and vectorization →](03-numpy-and-vectorization.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
