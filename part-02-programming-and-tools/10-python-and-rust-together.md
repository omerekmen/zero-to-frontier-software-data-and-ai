# 2.10 Python and Rust together

[Contents](../README.md) · [Part II](README.md) · [← 2.9 The Rust ML ecosystem](09-the-rust-ml-ecosystem.md) · [2.11 Software engineering for ML →](11-software-engineering-for-ml.md) · [Code](code/)

Chapter [2.9](09-the-rust-ml-ecosystem.md) moved finished models from Python into Rust programs. This chapter goes the other way: Rust code compiled into a Python module, so that a Python project can hand its slowest step to Rust and keep everything else. It builds one small package, `ridekit`, step by step: a first function, then the cost of every call across the border, a loop that NumPy cannot vectorize, a class, columns shared with Polars and PyArrow without a copy, and finally the wheel, the type stubs and the tests that make it a package other people can install. Every number comes from a saved run on the test machine, and timings are ranges over four runs unless a line says otherwise.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L3 | The map, a first extension module | Decide when Rust is worth it inside a Python project, and build, install and call a Rust function from Python |
| L4 | The cost of crossing, loops that do not vectorize, a Rust class | Design an interface that crosses the border rarely, release the GIL, and expose Rust state as a Python class |
| L5 | Arrow, packaging, typing and testing | Share columns with Polars and PyArrow without copying, and ship a typed, tested wheel that works on several Python versions |

**Prerequisites.** Chapter [2.7](07-rust-from-zero.md) (Rust), chapter [2.3](03-numpy-and-vectorization.md) (NumPy and what vectorization means), chapter [2.4](04-tabular-data-tools.md) (Polars and the ride data), and the Python packaging basics of chapter [2.2](02-python-for-ml.md). Chapter [2.8](08-numerical-rust.md)'s layer on floating-point order explains a small gap that appears in the crossing layer.

The environment: Rust 1.100.1 with the 2024 edition; from crates.io, pyo3 0.30.1, numpy 0.30.0 (the rust-numpy crate), pyo3-arrow 0.21.0 and arrow-array and arrow-schema 60.2.0; maturin 1.16.0 to build; Python 3.15 with NumPy 2.5.5, Polars 2.2.0, PyArrow 26.0.1, SciPy 1.18.1, pytest 9.2.0, mypy 2.4.1 and ruff 0.17.7, and uv 0.13.13 for the check across Python versions. The package lives in `rust/ch2_10`: the Rust module in `src/lib.rs`, the Python side of the package in `python/ridekit/`, the build settings in `Cargo.toml` and `pyproject.toml`, and the tests in `tests/`. The scripts that use it are in `python/`, named `ch2_10_*.py`.

## [L3] The map

Rust earns a place inside a Python project only after the cheaper steps have run out. First measure where the time goes, then use a library that already does the job (NumPy, Polars, SciPy), then rewrite the slow part as whole-array operations. What remains is the native-code case: a loop in which each step depends on the one before, an algorithm no library has, state that must persist between calls, or a component that must also run outside Python. Several packages this guide uses took that road: the list of projects in PyO3's README includes Polars, tokenizers, pydantic-core, orjson and cryptography.

The pieces this chapter uses:

| Piece | What it does | Version here |
| --- | --- | --- |
| PyO3 | A Rust crate for writing Python functions, classes and modules in Rust: it converts arguments and results and turns Rust errors into Python exceptions | 0.30.1 |
| maturin | Builds a PyO3 crate into a Python wheel, and can publish it | 1.16.0 |
| `numpy` (rust-numpy) | Reads NumPy arrays from Rust without copying, and creates new ones | 0.30.0 |
| `pyo3-arrow` and `arrow` | Receive and return Arrow columns through the Arrow PyCapsule interface, the protocol by which Polars, PyArrow and other libraries hand each other columns without copying | 0.21.0, 60.2.0 |
| `pyo3-polars` | Expression plugins for Polars written in Rust; mentioned, not used here | 0.28.0 |

The same job can be done in C or C++ with pybind11 or nanobind, in Cython, or with Numba's just-in-time compiler. Rust's case is the one this part of the guide has made: memory safety checked by the compiler, cargo, and the crates of chapter [2.9](09-the-rust-ml-ecosystem.md). Whatever the language, one rule shapes the design, and the layers below measure it: every crossing between Python and native code costs something, so a good interface crosses once per array, not once per element.

## [L3] A first extension module

A Python extension module is a shared library that the interpreter loads on `import`. PyO3 generates the code the interpreter expects; maturin compiles it and puts it into a wheel next to the package's Python files. Three files describe the project. `Cargo.toml`:

```toml
[package]
name = "ridekit"
version = "0.1.0"
edition = "2024"
description = "Chapter 2.10: ride-data functions written in Rust, called from Python"

[lib]
name = "_ridekit"
# cdylib: a shared library that Python can load; rlib: so that `cargo test` can link the Rust tests.
crate-type = ["cdylib", "rlib"]

[dependencies]
pyo3 = { version = "0.30.1", features = ["abi3-py311"] }
numpy = "0.30.0"
pyo3-arrow = "0.21.0"
arrow-array = "60.2.0"
arrow-schema = "60.2.0"
```

The feature `abi3-py311` builds against CPython's stable ABI, the subset of the interpreter's interface that does not change between versions, so one wheel serves Python 3.11 and every later version; the packaging layer tests that. It is 3.11 and not older because pyo3-arrow uses the buffer protocol, which joined the stable ABI in 3.11; the first build, with `abi3-py310`, failed to compile for that reason. `pyproject.toml` tells Python's build tools to use maturin:

```toml
[build-system]
requires = ["maturin>=1.16,<2"]
build-backend = "maturin"

[project]
name = "ridekit"
version = "0.1.0"
description = "Chapter 2.10: ride-data functions written in Rust, called from Python"
requires-python = ">=3.11"
dependencies = ["numpy>=2"]

[tool.maturin]
# The Python part of the package lives in python/ridekit; the compiled module becomes
# ridekit._ridekit inside it.
python-source = "python"
module-name = "ridekit._ridekit"
```

And `python/ridekit/__init__.py`, the Python face of the package, re-exports what the compiled module defines:

```python
"""ridekit: ride-data functions written in Rust (chapter 2.10)."""

from ridekit._ridekit import (
    RunningStats,
    ema,
    fare,
    fare_arrow,
    fares,
    total_list,
    total_numpy,
    values_address,
)

CITIES = ("Lisbon", "Porto", "Madrid", "Seville", "Valencia")  # the order of the city codes

__all__ = [
    "CITIES",
    "RunningStats",
    "ema",
    "fare",
    "fare_arrow",
    "fares",
    "total_list",
    "total_numpy",
    "values_address",
]
```

The first function in `src/lib.rs` is the fare rule behind chapter [2.4](04-tabular-data-tools.md)'s generated rides. The plain Rust part, `tariff`, knows nothing of Python and can be tested with `cargo test`; `fare` is the Python-facing wrapper. The excerpt also shows the module declaration at the end of the file:

```rust
/// The tariff behind the generated rides of chapter 2.4: city, base fare and price per km.
pub const TARIFF: [(&str, f64, f64); 5] = [
    ("Lisbon", 3.25, 0.95),
    ("Porto", 3.00, 0.90),
    ("Madrid", 3.50, 1.10),
    ("Seville", 2.90, 0.85),
    ("Valencia", 3.10, 0.92),
];

/// Base fare and price per km of a city, or `None` for a city the tariff does not have.
pub fn tariff(city: &str) -> Option<(f64, f64)> {
    TARIFF.iter().find(|t| t.0 == city).map(|t| (t.1, t.2))
}

/// The expected fare of one ride.
#[pyfunction]
fn fare(city: &str, distance_km: f64) -> PyResult<f64> {
    let (base, per_km) =
        tariff(city).ok_or_else(|| PyValueError::new_err(format!("unknown city {city:?}")))?;
    if distance_km.is_nan() || distance_km < 0.0 {
        return Err(PyValueError::new_err(format!(
            "distance_km must be zero or more, got {distance_km}"
        )));
    }
    Ok(base + per_km * distance_km)
}

// ... the functions and the class of the next layers ...

/// The module Python imports as `ridekit._ridekit`.
#[pymodule]
mod _ridekit {
    #[pymodule_export]
    use super::{
        RunningStats, ema, fare, fare_arrow, fares, total_list, total_numpy, values_address,
    };
}
```

`#[pyfunction]` generates the code that unpacks Python arguments into `&str` and `f64` and packs the result into a Python float; a `PyResult` that is `Err` becomes a raised exception. Building and installing, from `rust/ch2_10`:

```bash
maturin build --release -o dist
pip install --force-reinstall dist/ridekit-0.1.0-cp311-abi3-manylinux_2_34_x86_64.whl
```

In a virtual environment, `maturin develop --release` does both in one step. The clean build compiled 67 crates in 3 minutes on the test machine with Rust 1.100; after a change to `lib.rs` alone, a rebuild took under 2 seconds. The first and last lines of `maturin_build.log`:

```text
🍹 Building a mixed python/rust project
🐍 Found CPython 3.15 at /home/claude/env315/bin/python
🔗 Found pyo3 bindings with abi3-py3.11 support
   Compiling autocfg v1.5.1
   ...
    Finished `release` profile [optimized] target(s) in 2m 38s
📦 Built wheel for abi3 Python ≥ 3.11 to dist/ridekit-0.1.0-cp311-abi3-manylinux_2_34_x86_64.whl
```

`ch2_10_first.py` uses it:

```python
"""Chapter 2.10, layer 2: the first Rust function called from Python."""

import inspect

import numpy as np
import polars as pl
import ridekit
from ridekit import _ridekit


def fare_py(city: str, distance_km: float) -> float:
    """The same tariff in Python, for comparison."""
    base, per_km = {
        "Lisbon": (3.25, 0.95),
        "Porto": (3.00, 0.90),
        "Madrid": (3.50, 1.10),
        "Seville": (2.90, 0.85),
        "Valencia": (3.10, 0.92),
    }[city]
    return base + per_km * distance_km


# 1. Where the module came from, and what Python sees of the Rust function
print(f"1. {_ridekit.__name__} loaded from {_ridekit.__file__.split('/')[-1]}")
print(
    f"   ridekit.fare is {type(ridekit.fare).__name__}; its doc: {ridekit.fare.__doc__!r}"
)
print(f"   signature from the compiled module: fare{inspect.signature(ridekit.fare)}")

# 2. Calling it, and what Rust errors become in Python
print(
    f"2. fare('Madrid', 10.0) = {ridekit.fare('Madrid', 10.0)}, Python: {fare_py('Madrid', 10.0)}"
)
for args in [
    ("Paris", 3.0),
    ("Porto", -1.0),
    ("Porto", float("nan")),
    ("Porto", "3 km"),
]:
    try:
        ridekit.fare(*args)  # type: ignore[arg-type]
    except (ValueError, TypeError) as err:
        print(f"   fare{args!r}: {type(err).__name__}: {err}")

# 3. The tariff against the generated fares, which add noise with a standard deviation of 0.5
rides = pl.read_csv("data/rides.csv", columns=["city", "distance_km", "fare_eur"])
expected = np.array(
    [
        ridekit.fare(c, d)
        for c, d in zip(rides["city"], rides["distance_km"], strict=True)
    ]
)
gap = rides["fare_eur"].to_numpy() - expected
print(
    f"3. 1,000,000 rides: mean gap {gap.mean():+.4f}, standard deviation {gap.std():.4f} euros"
)
```

Output:

```text
1. ridekit._ridekit loaded from _ridekit.abi3.so
   ridekit.fare is builtin_function_or_method; its doc: 'The expected fare of one ride.'
   signature from the compiled module: fare(city, distance_km)
2. fare('Madrid', 10.0) = 14.5, Python: 14.5
   fare('Paris', 3.0): ValueError: unknown city "Paris"
   fare('Porto', -1.0): ValueError: distance_km must be zero or more, got -1
   fare('Porto', nan): ValueError: distance_km must be zero or more, got NaN
   fare('Porto', '3 km'): TypeError: must be real number, not str
3. 1,000,000 rides: mean gap +0.0005, standard deviation 0.5001 euros
```

**Reading it.** To Python the Rust function is an ordinary built-in function, like `len`: the doc comment above it became its `__doc__`, and PyO3 recorded the argument names, so `inspect` and editors can show the signature. The `.abi3.so` suffix marks a library built for the stable ABI. Each `Err(PyValueError::new_err(...))` arrived as a `ValueError` with its message, and the string passed as a distance never reached the Rust code: PyO3's conversion to `f64` refused it with a `TypeError`, as a Python built-in would. The explicit `is_nan` check matters, because `NaN < 0.0` is false, so without it a NaN distance would have passed and produced a NaN fare. Finally, the tariff is the right one: over the million rides the actual fares differ from it by +0.0005 euros on average, with a standard deviation of 0.5001, the noise the data generator added (chapter [2.4](04-tabular-data-tools.md)).

## [L4] The cost of crossing

Every call from Python into Rust does work before any of the function's own code runs: Python packs the arguments into objects, PyO3 checks their types and converts each into a Rust value, and the result is converted back into a Python object. To see how much that costs, the module has three more functions. `fares` takes whole NumPy arrays, cities as codes 0 to 4 and distances, and loops in Rust; `total_list` and `total_numpy` sum a million distances, one from a Python list and one from a NumPy array:

```rust
/// Expected fares for many rides at once. Cities are given as positions in the tariff
/// (0 = Lisbon, ..., 4 = Valencia); both arrays are read in place.
#[pyfunction]
fn fares<'py>(
    py: Python<'py>,
    city_codes: PyReadonlyArray1<'py, i64>,
    distance_km: PyReadonlyArray1<'py, f64>,
) -> PyResult<Bound<'py, PyArray1<f64>>> {
    let (codes, km) = (city_codes.as_slice()?, distance_km.as_slice()?);
    if codes.len() != km.len() {
        return Err(PyValueError::new_err(
            "city_codes and distance_km differ in length",
        ));
    }
    let mut out = Vec::with_capacity(km.len());
    for (&code, &d) in codes.iter().zip(km) {
        let (_, base, per_km) = usize::try_from(code)
            .ok()
            .and_then(|i| TARIFF.get(i))
            .ok_or_else(|| PyValueError::new_err(format!("city code {code} is not 0 to 4")))?;
        out.push(base + per_km * d);
    }
    Ok(out.into_pyarray(py))
}

/// The sum of a Python sequence of floats, converted to a `Vec` first.
#[pyfunction]
fn total_list(values: Vec<f64>) -> f64 {
    values.iter().sum()
}

/// The sum of a NumPy array of float64, read where it lies.
#[pyfunction]
fn total_numpy(values: PyReadonlyArray1<'_, f64>) -> PyResult<f64> {
    Ok(values.as_slice()?.iter().sum())
}
```

A `PyReadonlyArray1<f64>` is a borrowed view of a one-dimensional NumPy array; `as_slice` gives a `&[f64]` pointing at NumPy's own memory, and fails if the array is not contiguous. `into_pyarray` hands the `Vec` to a new NumPy array without copying it. A `Vec<f64>` argument, by contrast, makes PyO3 build a new Rust vector from the Python sequence, one element at a time. `ch2_10_crossing.py` times each way:

```python
"""Chapter 2.10, layer 3: what crossing between Python and Rust costs."""

import time
from collections.abc import Callable

import numpy as np
import polars as pl
import ridekit

TARIFF = {
    "Lisbon": (3.25, 0.95),
    "Porto": (3.00, 0.90),
    "Madrid": (3.50, 1.10),
    "Seville": (2.90, 0.85),
    "Valencia": (3.10, 0.92),
}


def fare_py(city: str, distance_km: float) -> float:
    base, per_km = TARIFF[city]
    return base + per_km * distance_km


def best_ms(f: Callable[[], object], repeat: int = 5) -> float:
    times = []
    for _ in range(repeat):
        t = time.perf_counter()
        f()
        times.append((time.perf_counter() - t) * 1e3)
    return min(times)


rides = pl.read_csv("data/rides.csv", columns=["city", "distance_km"])
n = rides.height
cities, km_list = rides["city"].to_list(), rides["distance_km"].to_list()
km = rides["distance_km"].to_numpy()
code_of = {c: i for i, c in enumerate(ridekit.CITIES)}
codes = rides["city"].replace_strict(code_of, return_dtype=pl.Int64).to_numpy()
base = np.array([TARIFF[c][0] for c in ridekit.CITIES])
per_km = np.array([TARIFF[c][1] for c in ridekit.CITIES])


def report(label: str, ms: float) -> None:
    print(f"   {label:<34} {ms:7.1f} ms  {ms * 1e6 / n:6.1f} ns per ride")


# 1. One call per ride, from a Python loop
print(f"1. one call per ride, {n:,} rides, best of 5:")
pairs = list(zip(cities, km_list, strict=True))
report("loop doing nothing", best_ms(lambda: [None for c, d in pairs]))
report("Python function", best_ms(lambda: [fare_py(c, d) for c, d in pairs]))
report(
    "Rust function (ridekit.fare)",
    best_ms(lambda: [ridekit.fare(c, d) for c, d in pairs]),
)

# 2. One call for all rides
print("2. one call for all rides:")
report(
    "NumPy indexing and arithmetic",
    best_ms(lambda: base[codes] + per_km[codes] * km),
)
report("Rust (ridekit.fares)", best_ms(lambda: ridekit.fares(codes, km)))
gap = np.abs(ridekit.fares(codes, km) - (base[codes] + per_km[codes] * km)).max()
print(f"   largest difference between the two: {gap}")

# 3. Getting a million floats across: a Python list must be converted, a NumPy array is read in place
print("3. summing the distances:")
report("Python sum(list)", best_ms(lambda: sum(km_list)))
report("Rust total_list(list), copies", best_ms(lambda: ridekit.total_list(km_list)))
report("NumPy km.sum()", best_ms(lambda: km.sum()))
report("Rust total_numpy(array), no copy", best_ms(lambda: ridekit.total_numpy(km)))
print(
    f"   sums: {sum(km_list):.2f}, {ridekit.total_list(km_list):.2f}, {km.sum():.2f}, {ridekit.total_numpy(km):.2f}"
)
```

Output (run 2 of 4):

```text
1. one call per ride, 1,000,000 rides, best of 5:
   loop doing nothing                    15.0 ms    15.0 ns per ride
   Python function                       72.2 ms    72.2 ns per ride
   Rust function (ridekit.fare)          79.0 ms    79.0 ns per ride
2. one call for all rides:
   NumPy indexing and arithmetic          5.5 ms     5.5 ns per ride
   Rust (ridekit.fares)                   1.8 ms     1.8 ns per ride
   largest difference between the two: 0.0
3. summing the distances:
   Python sum(list)                       8.1 ms     8.1 ns per ride
   Rust total_list(list), copies         12.6 ms    12.6 ns per ride
   NumPy km.sum()                         0.5 ms     0.5 ns per ride
   Rust total_numpy(array), no copy       0.6 ms     0.6 ns per ride
   sums: 3255266.15, 3255266.15, 3255266.15, 3255266.15
```

![One call per ride costs 70 to 95 ns whatever the language. ch2_10_crossing.py, sections 1 and 2: four runs, each the best of five](images/10-1-one-call-per-ride-costs-70.png)

*ch2\_10\_crossing.py, sections 1 and 2: four runs, each the best of five*

**Reading it.** Called once per ride, the Rust function was no faster than the Python one: 75.7 to 94.5 ns per ride against 68.8 to 88.6 for Python, whose own function was the quicker of the two in all four runs. The arithmetic is a few nanoseconds either way; the rest is the loop (13.4 to 15.8 ns per ride with nothing in it) and the crossing, which for Rust means converting a string and a float on the way in and a float on the way out. Called once for all rides, both ways took 1.3 to 5.6 ns per ride, 12 to 58 times less. Rust beat NumPy there, 1.3 to 1.8 ms against 3.1 to 5.6, because the NumPy expression builds three temporary arrays of a million values before the result, while the Rust loop makes one pass; both gave exactly the same fares.

The sums show what conversion alone costs. Handing a list of a million floats to `total_list` took 8.5 to 12.6 ms, more than Python's own `sum` over the same list (3.9 to 8.1 ms, less in every run): each element is a separate Python object that must be checked and unboxed into the new `Vec`. The NumPy array crossed for free, and `total_numpy` took 0.5 to 0.7 ms; NumPy's own `sum` took 0.3 to 0.5 ms, because it adds in pairs with vector instructions while Rust's `iter().sum()` adds strictly in order, as chapter [2.8](08-numerical-rust.md) explained. The rule for an interface follows: take NumPy arrays or Arrow columns, not Python lists, and put the loop on the Rust side of the border.

## [L4] Loops that do not vectorize, and the GIL

NumPy is fast when each output can be computed without the others. An *exponential moving average* is the standard counterexample: out\[i\] = α·x\[i\] + (1 − α)·out\[i − 1\], so every value waits for the one before it. Here it smooths the fares in time order into a running fare level, with α = 0.001. The Rust side is a plain function plus its Python wrapper:

```rust
/// Exponential moving average: `out[0] = x[0]`, `out[i] = alpha x[i] + (1 - alpha) out[i - 1]`.
/// Each value depends on the one before, so the loop cannot be split into independent pieces.
pub fn ema_slice(x: &[f64], alpha: f64) -> Vec<f64> {
    let mut out = Vec::with_capacity(x.len());
    let Some(&first) = x.first() else {
        return out;
    };
    let mut prev = first;
    for &v in x {
        prev = alpha * v + (1.0 - alpha) * prev;
        out.push(prev);
    }
    out
}

/// Exponential moving average of a NumPy array. With `release_gil`, other Python threads may
/// run while Rust computes.
#[pyfunction]
#[pyo3(signature = (values, alpha, release_gil = true))]
fn ema<'py>(
    py: Python<'py>,
    values: PyReadonlyArray1<'py, f64>,
    alpha: f64,
    release_gil: bool,
) -> PyResult<Bound<'py, PyArray1<f64>>> {
    if !(0.0..=1.0).contains(&alpha) {
        return Err(PyValueError::new_err(format!(
            "alpha must be between 0 and 1, got {alpha}"
        )));
    }
    let x = values.as_slice()?;
    let out = if release_gil {
        py.detach(|| ema_slice(x, alpha))
    } else {
        ema_slice(x, alpha)
    };
    Ok(out.into_pyarray(py))
}
```

The `signature` attribute gives `release_gil` a default, as in a Python `def`. The *GIL*, the global interpreter lock, lets only one thread at a time run Python code in a standard CPython process. Rust code called from Python holds it too, unless it lets go: `py.detach` releases the lock while the closure runs and takes it back afterwards. The compiler only accepts a closure that touches no Python objects, which is why the slice is taken first. `ch2_10_ema.py` compares a Python loop, SciPy, which can express this recurrence as a linear filter, and Rust, then runs Rust from two Python threads:

```python
"""Chapter 2.10, layer 4: a loop that does not vectorize, and the GIL."""

import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import polars as pl
import ridekit
from scipy.signal import lfilter

ALPHA = 0.001


def ema_py(x: list[float], alpha: float) -> list[float]:
    out, prev = [], x[0]
    for v in x:
        prev = alpha * v + (1 - alpha) * prev
        out.append(prev)
    return out


def ema_scipy(x: np.ndarray, alpha: float) -> np.ndarray:
    # The same recurrence as a linear filter; zi makes the first output equal x[0].
    y, _ = lfilter([alpha], [1.0, alpha - 1.0], x, zi=[(1.0 - alpha) * x[0]])
    return np.asarray(y)


def best_ms(f: Callable[[], object], repeat: int = 5) -> float:
    times = []
    for _ in range(repeat):
        t = time.perf_counter()
        f()
        times.append((time.perf_counter() - t) * 1e3)
    return min(times)


# 1. The smoothed fare level over time: an exponential moving average of the fares in time order
fares = pl.read_parquet("data/rides.parquet").sort("start")["fare_eur"].to_numpy()
as_list = fares.tolist()
rust, scipy_y, py = (
    ridekit.ema(fares, ALPHA),
    ema_scipy(fares, ALPHA),
    ema_py(as_list, ALPHA),
)
print(f"1. EMA of {fares.size:,} fares, alpha {ALPHA}: last value {rust[-1]:.4f}")
print(
    f"   largest gap to Rust: Python loop {np.abs(np.array(py) - rust).max():.1e}, SciPy {np.abs(scipy_y - rust).max():.1e}"
)
print(f"   Python loop        {best_ms(lambda: ema_py(as_list, ALPHA)):7.1f} ms")
print(f"   SciPy lfilter      {best_ms(lambda: ema_scipy(fares, ALPHA)):7.1f} ms")
print(f"   Rust ridekit.ema   {best_ms(lambda: ridekit.ema(fares, ALPHA)):7.1f} ms")

# 2. Two Python threads, each running Rust on half of a 20-million-value array
big = np.tile(fares, 20)
halves = np.array_split(big, 2)
print(
    f"2. {big.size:,} values; one call on all of it: {best_ms(lambda: ridekit.ema(big, ALPHA)):.0f} ms"
)


def both_halves(pool: ThreadPoolExecutor, release: bool) -> list[np.ndarray]:
    return list(pool.map(lambda h: ridekit.ema(h, ALPHA, release), halves))


with ThreadPoolExecutor(max_workers=2) as pool:
    for release in (False, True):
        ms = best_ms(lambda: both_halves(pool, release))  # noqa: B023 (called at once)
        print(f"   two threads, one half each, release_gil={release}: {ms:.0f} ms")
```

Output (run 4 of 4):

```text
1. EMA of 1,000,000 fares, alpha 0.001: last value 6.3880
   largest gap to Rust: Python loop 0.0e+00, SciPy 0.0e+00
   Python loop           54.2 ms
   SciPy lfilter          4.9 ms
   Rust ridekit.ema       3.0 ms
2. 20,000,000 values; one call on all of it: 121 ms
   two threads, one half each, release_gil=False: 148 ms
   two threads, one half each, release_gil=True: 89 ms
```

**Reading it.** All three gave identical results, to the last bit: they perform the same multiplications and additions in the same order. Over four runs the Python loop took 50.8 to 55.2 ms, SciPy 4.4 to 5.3 ms and Rust 2.9 to 3.6 ms. Rust was 15 to 18 times faster than the loop, but only 1.5 to 1.7 times faster than SciPy: before writing Rust for a loop like this, check whether a library already has it under another name, here a first-order linear filter.

The second part is about the lock. With the GIL held, two threads each running Rust on half of 20 million values took 136 to 148 ms, no better than one call on all of it (120 to 152 ms): the second thread waited for the first. With the GIL released they took 80 to 89 ms, 54 to 74 percent of the single call's time in the same run, against the half that the test machine's two cores allow at best. (Each half restarts the average, so this measures the workload, not a correct split of one moving average.) Release the GIL in any Rust function that runs long enough to matter and touches no Python objects. One caution: while the lock is released, Python code in another thread could write to the same NumPy array, so arrays shared between threads should not be modified during the call. Python also has a free-threaded build without the GIL (PEP 703); the packaging layer shows what it means for this wheel.

## [L4] A Rust class

Some computations need state that lives between calls: statistics over a stream of data that never fits in memory at once, a model being updated, a connection. `#[pyclass]` turns a Rust struct into a Python class, and `#[pymethods]` exposes its methods. `RunningStats` keeps the count, mean and variance of a stream with Welford's update from chapter [2.8](08-numerical-rust.md), and can merge two streams with the pairwise formula of Chan, Golub and LeVeque:

```rust
/// Count, mean and variance of a stream of numbers, updated as values arrive (Welford's method).
#[pyclass(module = "ridekit")]
#[derive(Default)]
struct RunningStats {
    n: u64,
    mean: f64,
    m2: f64,
}

#[pymethods]
impl RunningStats {
    #[new]
    fn new() -> Self {
        Self::default()
    }

    /// Add one value.
    fn push(&mut self, x: f64) {
        self.n += 1;
        let d = x - self.mean;
        self.mean += d / self.n as f64;
        self.m2 += d * (x - self.mean);
    }

    /// Add every value of a NumPy array of float64.
    fn extend(&mut self, values: PyReadonlyArray1<'_, f64>) -> PyResult<()> {
        for &x in values.as_slice()? {
            self.push(x);
        }
        Ok(())
    }

    /// Fold in the statistics of another stream (the pairwise formula of Chan, Golub and LeVeque).
    fn merge(&mut self, other: PyRef<'_, Self>) {
        if other.n == 0 {
            return;
        }
        let n = self.n + other.n;
        let d = other.mean - self.mean;
        self.mean += d * other.n as f64 / n as f64;
        self.m2 += other.m2 + d * d * (self.n as f64) * (other.n as f64) / n as f64;
        self.n = n;
    }

    #[getter]
    fn count(&self) -> u64 {
        self.n
    }

    #[getter]
    fn mean(&self) -> f64 {
        if self.n == 0 { f64::NAN } else { self.mean }
    }

    /// The sample variance, dividing by n - 1.
    #[getter]
    fn variance(&self) -> f64 {
        if self.n < 2 {
            f64::NAN
        } else {
            self.m2 / (self.n - 1) as f64
        }
    }

    fn __repr__(&self) -> String {
        format!(
            "RunningStats(count={}, mean={:.4}, variance={:.4})",
            self.n,
            self.mean(),
            self.variance()
        )
    }
}
```

`#[new]` is the constructor Python calls as `RunningStats()`, `#[getter]` makes a read-only property, and a dunder method such as `__repr__` is picked up by name. The fields themselves stay private to Rust. `ch2_10_stats.py` feeds it the fares in chunks, then in two separate streams, and then tries a few things Python should not be allowed to do:

```python
"""Chapter 2.10, layer 5: a Rust class used from Python."""

import time
from collections.abc import Callable

import numpy as np
import polars as pl
from ridekit import RunningStats

rides = pl.read_parquet("data/rides.parquet").sort("start")
fares = rides["fare_eur"].to_numpy()
card = (rides["payment"] == "card").to_numpy()

# 1. A stream: the fares arrive in chunks of 100,000, in time order
stats = RunningStats()
for chunk in np.array_split(fares, 10):
    stats.extend(chunk)
print(f"1. {stats}")
print(
    f"   NumPy on all at once: mean {fares.mean():.4f}, variance {fares.var(ddof=1):.4f}"
)

# 2. Two streams kept apart, then merged
by_card, by_cash = RunningStats(), RunningStats()
by_card.extend(fares[card])
by_cash.extend(fares[~card])
print(
    f"2. card {by_card.count:,} rides, mean {by_card.mean:.4f}; cash {by_cash.count:,}, mean {by_cash.mean:.4f}"
)
by_card.merge(by_cash)
print(f"   merged: {by_card}")
print(
    f"   gaps to step 1: mean {abs(by_card.mean - stats.mean):.1e}, variance {abs(by_card.variance - stats.variance):.1e}"
)

# 3. One value per call against one array per call
one = RunningStats()
t = time.perf_counter()
for x in fares.tolist():
    one.push(x)
per_value = (time.perf_counter() - t) * 1e3
whole = RunningStats()
t = time.perf_counter()
whole.extend(fares)
per_array = (time.perf_counter() - t) * 1e3
print(
    f"3. push() per value: {per_value:.0f} ms; extend() once: {per_array:.1f} ms; same mean: {one.mean == whole.mean}"
)

# 4. What Python may and may not do with it
attempts: list[tuple[str, Callable[[], object]]] = [
    ("stats.count = 0", lambda: setattr(stats, "count", 0)),
    ("stats.merge(stats)", lambda: stats.merge(stats)),
    ("stats.extend([1.0, 2.0])", lambda: stats.extend([1.0, 2.0])),  # type: ignore[arg-type]
]
for code, attempt in attempts:
    try:
        attempt()
    except (AttributeError, RuntimeError, TypeError) as err:
        print(f"4. {code}: {type(err).__name__}: {err}")
```

Output (run 4 of 4):

```text
1. RunningStats(count=1000000, mean=6.4467, variance=4.9775)
   NumPy on all at once: mean 6.4467, variance 4.9775
2. card 799,854 rides, mean 6.4482; cash 200,146, mean 6.4408
   merged: RunningStats(count=1000000, mean=6.4467, variance=4.9775)
   gaps to step 1: mean 1.1e-13, variance 9.4e-14
3. push() per value: 69 ms; extend() once: 6.0 ms; same mean: True
4. stats.count = 0: AttributeError: attribute 'count' of 'ridekit.RunningStats' objects is not writable
4. stats.merge(stats): RuntimeError: Already mutably borrowed
4. stats.extend([1.0, 2.0]): TypeError: 'list' object is not an instance of 'ndarray'
```

**Reading it.** Fed ten chunks, the stream matched NumPy's mean and variance over the whole array, and two streams merged afterwards matched the single stream to about 1e-13, the rounding of a different order of operations. That is what makes the class useful for data that arrives in pieces, or that is split across workers whose results are combined at the end. The same lesson as the crossing layer appears again: `push` once per value took 69 to 82 ms over four runs, `extend` with the whole array 6.0 to 6.5 ms. The last lines show the guarantees PyO3 adds at the border. A getter without a setter is read-only. `stats.merge(stats)` would need `stats` borrowed mutably and immutably at once, which the Rust compiler forbids at compile time; across the border PyO3 checks the same rule at run time, like a `RefCell`, and raises an exception instead of corrupting memory. And `extend` accepts only a NumPy array of float64, as its signature says.

## [L5] Arrow: sharing columns without copying

NumPy arrays cover numbers in one dimension well, but data work runs on DataFrames, with strings, missing values and columns split into chunks. Apache Arrow is the columnar memory format that Polars, PyArrow, DuckDB and others share. Its C Data Interface fixes how a column is laid out in memory, a values buffer, a validity bitmap for the nulls and offsets for strings, so that two libraries in one process can hand a column over as a pair of pointers. The Arrow PyCapsule interface is the Python side of that: an object that offers `__arrow_c_array__` or `__arrow_c_stream__` hands over its data that way, and any library that understands the protocol can read it. A Polars Series and a PyArrow array both do.

`fare_arrow` takes two such columns, of any of Arrow's three string types for the cities and float64 for the distances, through pyo3-arrow's `AnyArray`, and returns an Arrow column:

```rust
/// Base fare and price per km for each row of an Arrow string array; null where the city is null.
fn tariff_rows(cities: &ArrayRef) -> PyResult<Vec<Option<(f64, f64)>>> {
    let look = |c: Option<&str>| -> PyResult<Option<(f64, f64)>> {
        match c {
            None => Ok(None),
            Some(c) => tariff(c)
                .map(Some)
                .ok_or_else(|| PyValueError::new_err(format!("unknown city {c:?}"))),
        }
    };
    match cities.data_type() {
        DataType::Utf8 => cities.as_string::<i32>().iter().map(look).collect(),
        DataType::LargeUtf8 => cities.as_string::<i64>().iter().map(look).collect(),
        DataType::Utf8View => cities.as_string_view().iter().map(look).collect(),
        other => Err(PyValueError::new_err(format!(
            "cities must be strings, got Arrow type {other}"
        ))),
    }
}

/// Expected fares from two Arrow columns, such as Polars Series or PyArrow arrays, received
/// without copying through the Arrow PyCapsule interface. Returns an Arrow chunked array with
/// nulls where an input is null.
#[pyfunction]
fn fare_arrow(
    py: Python<'_>,
    cities: AnyArray,
    distance_km: AnyArray,
) -> PyArrowResult<PyChunkedArray> {
    let (cities, _) = cities.into_chunked_array()?.into_inner();
    let (km, _) = distance_km.into_chunked_array()?.into_inner();
    let lengths = |c: &[ArrayRef]| c.iter().map(|a| a.len()).collect::<Vec<_>>();
    if lengths(&cities) != lengths(&km) {
        return Err(
            PyValueError::new_err("the two columns are chunked differently; rechunk them").into(),
        );
    }
    let chunks = py.detach(|| -> PyResult<Vec<ArrayRef>> {
        cities
            .iter()
            .zip(&km)
            .map(|(c, d)| {
                let d = d.as_primitive_opt::<Float64Type>().ok_or_else(|| {
                    PyValueError::new_err(format!(
                        "distance_km must be float64, got {}",
                        d.data_type()
                    ))
                })?;
                let out: Float64Array = tariff_rows(c)?
                    .into_iter()
                    .zip(d.iter())
                    .map(|(t, d)| Some(t?.0 + t?.1 * d?))
                    .collect();
                Ok(Arc::new(out) as ArrayRef)
            })
            .collect()
    })?;
    let field = Arc::new(Field::new("fare", DataType::Float64, true));
    Ok(PyChunkedArray::try_new(chunks, field)?)
}

/// Where the first chunk of a float64 Arrow column keeps its numbers, to check from Python that
/// nothing was copied on the way in.
#[pyfunction]
fn values_address(values: AnyArray) -> PyArrowResult<usize> {
    let (chunks, _) = values.into_chunked_array()?.into_inner();
    let first = chunks
        .first()
        .and_then(|c| c.as_primitive_opt::<Float64Type>())
        .ok_or_else(|| PyValueError::new_err("expected a non-empty float64 column"))?;
    Ok(first.values().as_ptr() as usize)
}
```

Arrow's nulls map onto Rust's `Option`: iterating an Arrow array yields `Some(value)` or `None`, and the `?` operators in `Some(t?.0 + t?.1 * d?)` make the fare null whenever the city or the distance is. Collecting `Option<f64>` values into a `Float64Array` builds the validity bitmap. `ch2_10_arrow.py` sends Polars and PyArrow columns through it:

```python
"""Chapter 2.10, layer 6: Arrow columns from Polars and PyArrow into Rust, without copying."""

import time
from collections.abc import Callable

import polars as pl
import pyarrow as pa  # type: ignore[import-untyped]
import ridekit

BASE = dict(zip(ridekit.CITIES, [3.25, 3.00, 3.50, 2.90, 3.10], strict=True))
PER_KM = dict(zip(ridekit.CITIES, [0.95, 0.90, 1.10, 0.85, 0.92], strict=True))


def best_ms(f: Callable[[], object], repeat: int = 5) -> float:
    times = []
    for _ in range(repeat):
        t = time.perf_counter()
        f()
        times.append((time.perf_counter() - t) * 1e3)
    return min(times)


rides = pl.read_parquet("data/rides.parquet")
city, km = rides["city"], rides["distance_km"]

# 1. Two Polars Series in, an Arrow column out, wrapped back into a Polars Series
result = ridekit.fare_arrow(city, km)
fares = pl.Series(result)
print(f"1. Polars exports the city column as Arrow type {pa.chunked_array(city).type}")
print(
    f"   fare_arrow returned {type(result).__name__}; as a Series: {fares.dtype}, {fares.len():,} values"
)
expected = rides.select(
    pl.col("city").replace_strict(BASE)
    + pl.col("city").replace_strict(PER_KM) * pl.col("distance_km")
).to_series()
print(
    f"   largest gap to the same fare as a Polars expression: {(fares - expected).abs().max()!r}"
)

# 2. No copy on the way in: Rust reads the numbers where Polars keeps them
print(
    f"2. address of the distances: Polars via NumPy view {km.to_numpy().ctypes.data:#x}"
)
print(
    f"                             seen by Rust          {ridekit.values_address(km):#x}"
)
pa_km = km.to_arrow()
print(
    f"   through PyArrow: buffer {pa_km.buffers()[1].address:#x}, seen by Rust {ridekit.values_address(pa_km):#x}"
)

# 3. Missing values travel as Arrow nulls; a bad value is an error
small = ridekit.fare_arrow(
    pl.Series(["Lisbon", None, "Porto"]), pl.Series([1.0, 2.0, None])
)
print(f"3. with nulls: {pl.Series(small).to_list()}")
try:
    ridekit.fare_arrow(pa.array(["Paris"]), pa.array([1.0]))
except ValueError as err:
    print(f"   PyArrow input with an unknown city: ValueError: {err}")

# 4. Speed for a million rides
print("4. best of 5:")
print(
    f"   Polars expression (replace_strict)   {best_ms(lambda: rides.select(pl.col('city').replace_strict(BASE) + pl.col('city').replace_strict(PER_KM) * pl.col('distance_km'))):6.1f} ms"
)
print(
    f"   Rust fare_arrow, back to a Series    {best_ms(lambda: pl.Series(ridekit.fare_arrow(city, km))):6.1f} ms"
)
```

Output (run 4 of 4):

```text
1. Polars exports the city column as Arrow type string_view
   fare_arrow returned ChunkedArray; as a Series: Float64, 1,000,000 values
   largest gap to the same fare as a Polars expression: 0.0
2. address of the distances: Polars via NumPy view 0x7f2ad9c00840
                             seen by Rust          0x7f2ad9c00840
   through PyArrow: buffer 0x7f2ad9c00840, seen by Rust 0x7f2ad9c00840
3. with nulls: [4.2, None, None]
   PyArrow input with an unknown city: ValueError: unknown city "Paris"
4. best of 5:
   Polars expression (replace_strict)     28.0 ms
   Rust fare_arrow, back to a Series      19.1 ms
```

**Reading it.** Polars exported its strings as `string_view`, Arrow's newest string layout, which keeps short strings inline and points into a shared buffer for long ones; that is why `tariff_rows` handles three string types, and an extension that handled only the classic `Utf8` would have rejected Polars' column. The result came back as an Arrow chunked array, which `pl.Series` took in through the same protocol, and it agreed exactly with the fare computed by a Polars expression.

The addresses settle the question of copies. The distances that Rust read sat at the very address where Polars keeps them, the same address NumPy's zero-copy view reports; passed through PyArrow first, they were still there. A million distances crossed into Rust and nothing was copied. Nulls crossed as nulls, in both directions, and an unknown city in a PyArrow column became a `ValueError`. For speed, Rust was a little faster than the Polars expression in every run: 17.1 to 19.1 ms against 21.2 to 28.0 over four runs. That is the honest finding: when Polars can express a computation, its own expression comes close and needs no compiler. An Arrow function in Rust pays off for computations that Polars cannot express, and for code that must serve several libraries at once, since the same function accepted Polars and PyArrow columns without a line specific to either. To add such a function to Polars' own expression language, the `pyo3-polars` crate builds expression plugins.

## [L5] Packaging, typing and testing

A module that works on the author's machine is not yet a package. Three more things make it one: a wheel that installs where its users are, type information for their editors and type checkers, and tests that run against the installed wheel.

**The wheel.** Its name, `ridekit-0.1.0-cp311-abi3-manylinux_2_34_x86_64.whl`, is its compatibility statement: CPython 3.11 or later (`cp311`), through the stable ABI (`abi3`), on x86-64 Linux with glibc 2.34 or newer (`manylinux_2_34`), the baseline maturin found on this build machine. A wheel for older Linux systems is built in the manylinux containers or with `--zig`, which defaults to `manylinux_2_17`; other operating systems need their own builds, and `maturin generate-ci github` writes a GitHub Actions workflow that builds and publishes them. Its contents, from `python -m zipfile -l`:

```text
File Name                                             Modified             Size
ridekit/__init__.py                            1980-01-01 00:00:00          474
ridekit/_ridekit.abi3.so                       1980-01-01 00:00:00     17046960
ridekit/_ridekit.pyi                           1980-01-01 00:00:00         1065
ridekit/py.typed                               1980-01-01 00:00:00            0
ridekit-0.1.0.dist-info/METADATA               1980-01-01 00:00:00          178
ridekit-0.1.0.dist-info/WHEEL                  1980-01-01 00:00:00          108
ridekit-0.1.0.dist-info/sboms/ridekit.cyclonedx.json 1980-01-01 00:00:00       115509
ridekit-0.1.0.dist-info/RECORD                 1980-01-01 00:00:00          624
```

The compiled library is 17.0 MB, and the compressed wheel 3.76 MB; `maturin build --strip` cut them to 13.0 MB and 3.36 MB. The fixed 1980 dates make builds of the same source byte-for-byte comparable, and maturin added a software bill of materials, a CycloneDX file that lists the 98 crates of the dependency tree, so that users can check them against security advisories. The script `shell/ch2_10_abi3.sh` installs the one wheel into a fresh environment for each of several Python versions, using uv, and calls it from each:

```bash
#!/usr/bin/env bash
# Chapter 2.10: install the one abi3 wheel into several Python versions and call it from each.
# Needs uv; run from rust/ch2_10 after `maturin build --release -o dist`.
set -u
wheel=$(ls dist/ridekit-*.whl)
echo "wheel: $(basename "$wheel")"
for py in 3.11 3.12 3.13 3.14 3.15 3.15t; do
    dir=$(mktemp -d)
    uv venv -q --python "$py" "$dir/venv" 2>/dev/null || { echo "$py: no interpreter"; continue; }
    if uv pip install -q --python "$dir/venv/bin/python" "$wheel" 2>"$dir/err"; then
        "$dir/venv/bin/python" -c '
import sys, numpy as np, ridekit
fare = ridekit.fare("Madrid", 10.0)
ema = ridekit.ema(np.array([10.0, 20.0]), 0.5).tolist()
print(f"{sys.version.split()[0]:<8} fare {fare}, ema {ema}, numpy {np.__version__}")'
    else
        echo "$py: install refused: $(grep -m1 -iE "not compatible|no matching|unsupported|can.t be installed|hint" "$dir/err" | sed 's/^ *//')"
    fi
    rm -rf "$dir"
done
```

Its output, `abi3.out`:

```text
wheel: ridekit-0.1.0-cp311-abi3-manylinux_2_34_x86_64.whl
3.11.15  fare 14.5, ema [10.0, 15.0], numpy 2.4.6
3.12.13  fare 14.5, ema [10.0, 15.0], numpy 2.5.5
3.13.18  fare 14.5, ema [10.0, 15.0], numpy 2.5.5
3.14.6   fare 14.5, ema [10.0, 15.0], numpy 2.5.5
3.15.2   fare 14.5, ema [10.0, 15.0], numpy 2.5.5
3.15t: install refused: hint: You're using free-threaded CPython 3.15 (`cp315t`), but the wheel was built for the stable ABI (`abi3`), which requires a GIL-enabled interpreter
```

One file served five Python versions, each with whatever NumPy its resolver chose, 2.4.6 on 3.11 and 2.5.5 elsewhere. The free-threaded build of 3.15 refused it, because this stable ABI, `abi3`, assumes the GIL. Python 3.15 adds a second stable ABI that free-threaded builds can load, `abi3t` ([PEP 803](https://peps.python.org/pep-0803/)); until the wheel is built for it, supporting that build means compiling a separate `cp315t` wheel without `abi3`, and checking that the Rust code is safe when Python threads really run at the same time.

**Type information.** To a type checker the compiled module is opaque, so the package ships a stub file, `python/ridekit/_ridekit.pyi`, and the empty marker file `py.typed` that tells checkers to use it:

```python
"""Type stubs for the compiled module: what mypy and editors know about it."""

from collections.abc import Sequence
from typing import Any

import numpy as np
import numpy.typing as npt

def fare(city: str, distance_km: float) -> float: ...
def fares(
    city_codes: npt.NDArray[np.int64], distance_km: npt.NDArray[np.float64]
) -> npt.NDArray[np.float64]: ...
def total_list(values: Sequence[float]) -> float: ...
def total_numpy(values: npt.NDArray[np.float64]) -> float: ...
def ema(
    values: npt.NDArray[np.float64], alpha: float, release_gil: bool = True
) -> npt.NDArray[np.float64]: ...
def fare_arrow(cities: Any, distance_km: Any) -> Any: ...
def values_address(values: Any) -> int: ...

class RunningStats:
    def __init__(self) -> None: ...
    def push(self, x: float) -> None: ...
    def extend(self, values: npt.NDArray[np.float64]) -> None: ...
    def merge(self, other: RunningStats) -> None: ...
    @property
    def count(self) -> int: ...
    @property
    def mean(self) -> float: ...
    @property
    def variance(self) -> float: ...
```

The Arrow functions are typed `Any`, because the PyCapsule protocol is a set of methods rather than a class to name. `ch2_10_typing_bugs.py` makes four mistakes on purpose:

```python
"""Chapter 2.10, layer 7: mistakes that mypy finds through the stub file _ridekit.pyi.

This file is meant to fail `mypy`; it is not meant to run.
"""

import ridekit

total: str = ridekit.fare("Madrid", 10.0)
ridekit.fare("Madrid", "10 km")
ridekit.RunningStats().count = 3
ridekit.ema([1.0, 2.0], 0.5)
```

`mypy ch2_10_typing_bugs.py`:

```text
ch2_10_typing_bugs.py:8: error: Incompatible types in assignment (expression has type "float", variable has type "str")  [assignment]
ch2_10_typing_bugs.py:9: error: Argument 2 to "fare" has incompatible type "str"; expected "float"  [arg-type]
ch2_10_typing_bugs.py:10: error: Property "count" defined in "RunningStats" is read-only  [misc]
ch2_10_typing_bugs.py:11: error: Argument 1 to "ema" has incompatible type "list[float]"; expected "ndarray[tuple[Any, ...], dtype[float64]]"  [arg-type]
Found 4 errors in 1 file (checked 1 source file)
```

All four were found before running anything; at run time, three of them would have raised the errors of the earlier layers, and the first would have passed silently. A stub is written by hand and can drift from the Rust code, so the tests below exercise every function the stub declares; PyO3 also has an experimental feature, `experimental-inspect`, that generates stubs from the Rust signatures.

**Tests.** The Rust functions that know nothing of Python are tested by `cargo test`, from the `tests` module at the bottom of `lib.rs`:

```text
test tests::ema_starts_at_the_first_value_and_follows_the_recurrence ... ok
test tests::tariff_knows_the_five_cities ... ok
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

The border itself, conversions, errors, nulls and copies, can only be tested from Python, against the installed wheel. `tests/test_ridekit.py`:

```python
"""Tests of the compiled module, run with pytest against the installed wheel."""

import math

import numpy as np
import polars as pl
import pyarrow as pa  # type: ignore[import-untyped]
import pytest
import ridekit


def test_fare_follows_the_tariff() -> None:
    assert ridekit.fare("Madrid", 10.0) == pytest.approx(3.50 + 1.10 * 10.0)
    assert ridekit.fare("Lisbon", 0.0) == 3.25


@pytest.mark.parametrize(
    ("city", "km"), [("Paris", 1.0), ("Porto", -1.0), ("Porto", math.nan)]
)
def test_bad_input_raises_value_error(city: str, km: float) -> None:
    with pytest.raises(ValueError):
        ridekit.fare(city, km)


def test_vectorized_fares_match_one_at_a_time() -> None:
    rng = np.random.default_rng(0)
    codes = rng.integers(0, 5, 1000)
    km = rng.uniform(0, 30, 1000)
    one_by_one = [
        ridekit.fare(ridekit.CITIES[c], d) for c, d in zip(codes, km, strict=True)
    ]
    np.testing.assert_allclose(ridekit.fares(codes, km), one_by_one, rtol=0, atol=0)
    with pytest.raises(ValueError):
        ridekit.fares(np.array([5]), np.array([1.0]))


def test_ema_follows_the_recurrence() -> None:
    np.testing.assert_array_equal(
        ridekit.ema(np.array([10.0, 20.0, 20.0]), 0.5), [10.0, 15.0, 17.5]
    )
    assert ridekit.ema(np.array([]), 0.5).size == 0
    with pytest.raises(ValueError):
        ridekit.ema(np.array([1.0]), 1.5)


def test_running_stats_match_numpy_and_merge() -> None:
    x = np.random.default_rng(1).normal(5, 2, 10_001)
    a, b = ridekit.RunningStats(), ridekit.RunningStats()
    a.extend(x[:3000])
    b.extend(x[3000:])
    a.merge(b)
    assert a.count == x.size
    assert a.mean == pytest.approx(x.mean(), rel=1e-12)
    assert a.variance == pytest.approx(x.var(ddof=1), rel=1e-12)
    assert math.isnan(ridekit.RunningStats().mean)


def test_fare_arrow_accepts_polars_and_pyarrow_with_nulls() -> None:
    got = ridekit.fare_arrow(pl.Series(["Porto", None]), pl.Series([2.0, 1.0]))
    assert pl.Series(got).to_list() == [pytest.approx(4.8), None]
    got = ridekit.fare_arrow(pa.array(["Seville"]), pa.array([None], type=pa.float64()))
    assert pl.Series(got).to_list() == [None]


def test_arrow_input_is_not_copied() -> None:
    km = pl.Series([1.0, 2.0, 3.0])
    assert ridekit.values_address(km) == km.to_numpy().ctypes.data
```

`python -m pytest -v tests`, from `rust/ch2_10`:

```text
tests/test_ridekit.py::test_fare_follows_the_tariff PASSED               [ 11%]
tests/test_ridekit.py::test_bad_input_raises_value_error[Paris-1.0] PASSED [ 22%]
tests/test_ridekit.py::test_bad_input_raises_value_error[Porto--1.0] PASSED [ 33%]
tests/test_ridekit.py::test_bad_input_raises_value_error[Porto-nan] PASSED [ 44%]
tests/test_ridekit.py::test_vectorized_fares_match_one_at_a_time PASSED  [ 55%]
tests/test_ridekit.py::test_ema_follows_the_recurrence PASSED            [ 66%]
tests/test_ridekit.py::test_running_stats_match_numpy_and_merge PASSED   [ 77%]
tests/test_ridekit.py::test_fare_arrow_accepts_polars_and_pyarrow_with_nulls PASSED [ 88%]
tests/test_ridekit.py::test_arrow_input_is_not_copied PASSED             [100%]
============================== 9 passed in 0.73s ===============================
```

**Reading it.** The two kinds of test check different things. `cargo test` checks the algorithm, quickly and without Python; pytest checks what users actually call, the installed wheel, including the conversions and errors that exist only at the border. The vectorized fares are compared with the one-at-a-time ones to the last bit (`rtol=0, atol=0`), which is fair because both run the same arithmetic in Rust. In continuous integration the sequence is: build the wheel, install it into a clean environment, run both test suites and mypy, then publish. Installing before testing matters: a test that imports the source directory instead of the installed package never checks the build.

## Summary

- **When.** Rust inside a Python project is the last step, after measuring, after looking for a library, after vectorizing. It pays for loops whose steps depend on each other, algorithms no library has, state kept across calls, and code that must also run outside Python.
- **How.** PyO3 turns Rust functions, structs and modules into Python ones, converting arguments and results and turning `Err` values into exceptions; maturin builds the crate into a wheel. A clean build of the chapter's package took 3 minutes, and a rebuild after a change under 2 seconds.
- **Crossing costs.** Called once per ride, the Rust fare function was no faster than the Python one, 70 to 95 ns either way; called once for a million rides, both NumPy and Rust took 1.3 to 5.6 ns per ride. Copying a Python list into a `Vec` cost more than summing it in Python; a NumPy array crossed for free. Cross once per array, never once per element.
- **Loops that do not vectorize.** A moving average ran 15 to 18 times faster in Rust than in a Python loop, but only 1.5 to 1.7 times faster than SciPy's linear filter, which computes the same recurrence. Releasing the GIL with `py.detach` let two Python threads run Rust in parallel, 80 to 89 ms against 136 to 148 ms.
- **Classes.** `#[pyclass]` keeps Rust state behind Python methods and properties; PyO3 enforces read-only properties and Rust's borrowing rules at run time, raising exceptions instead of corrupting memory.
- **Arrow.** Through the Arrow PyCapsule interface, Polars and PyArrow columns reached Rust without a single copy, nulls included, and the result went back into Polars the same way. For a computation Polars can express, its own expression was as fast.
- **Shipping.** One `abi3` wheel served Python 3.11 to 3.15; the free-threaded build refused it. A stub file gives mypy and editors the types the compiled module cannot, and the tests run in two layers: `cargo test` for the algorithms, pytest against the installed wheel for the border.

## Cheat sheet

| Task | Rust and Python |
| --- | --- |
| A function Python can call | `#[pyfunction] fn f(x: f64) -> PyResult<f64>` |
| Raise a Python exception | `Err(PyValueError::new_err("message"))` |
| Default and keyword arguments | `#[pyo3(signature = (values, alpha, release_gil = true))]` |
| The module | `#[pymodule] mod _name { #[pymodule_export] use super::{f, g}; }` |
| Read a NumPy array without copying | `values: PyReadonlyArray1<'py, f64>`, then `values.as_slice()?` |
| Return a NumPy array without copying | `vec.into_pyarray(py)` |
| Release the GIL | `py.detach(\|\| work(slice))` |
| A class | `#[pyclass] struct S {..}` with `#[pymethods] impl S { #[new] fn new() -> Self, #[getter] fn x(&self) }` |
| Take any Arrow column | `values: AnyArray`, then `values.into_chunked_array()?` (pyo3-arrow) |
| Return an Arrow column | `PyChunkedArray::try_new(chunks, field)?`; in Python `pl.Series(result)` |
| One wheel for many Python versions | `pyo3 = { version = "0.30.1", features = ["abi3-py311"] }` |
| Build and install | `maturin build --release -o dist`, then `pip install dist/*.whl`; or `maturin develop --release` in a virtual environment |
| Smaller library | `maturin build --release --strip` |
| Wheels for old Linux systems | `maturin build --release --zig` (manylinux\_2\_17 by default) |
| A CI workflow for every platform | `maturin generate-ci github` |
| Types for the compiled module | `_name.pyi` next to it, plus an empty `py.typed` |
| Test | `cargo test` for pure Rust; `pytest` against the installed wheel |

## Exercises

The answer sketches cite a second extension module, `ridekit_exercises`, built from `rust/ch2_10_exercises` (which uses the chapter's crate as a Rust library, the reason for its `rlib` crate type), and the script `python/ch2_10_exercises.py`, whose saved output is `ch2_10_exercises.out`. Timings are ranges over four runs.

**L3.**

1. Write `count_by_city`, which takes a list of city names and returns a dict of counts, in Rust. Compare it with `collections.Counter` and with Polars' `value_counts` on the million rides.
2. Write a fare function that looks a city code up in the tariff without checking its range, and call it with code 7. What reaches Python, and does `except Exception` catch it?

**L4.**

3. Compute the moving average of each row of a 2-D array, 20 rows of a million fares, in one call that processes the rows in parallel with rayon and the GIL released. Compare it with one call of `ridekit.ema` per row.
4. Can a `ridekit.RunningStats` be pickled, and so sent to a worker process? Write a version that can, and use it to compute statistics in worker processes.

**L5.**

5. Write a function that takes a whole table in one argument, a Polars DataFrame or a PyArrow table, and finds the city and distance columns by name.
6. What does releasing the GIL cost? Time `ridekit.ema` on an array of 10 values with and without releasing it.

**Answer sketches.**

1. A `Vec<String>` argument and a `HashMap<String, u64>` result are all it takes; PyO3 converts the list and builds the dict. The counts agreed with `Counter` (Madrid 349,767), but Rust took 68 to 77 ms, `Counter` 27 to 40 ms and Polars 11.3 to 16.2 ms (line 1). The Rust version copies a million Python strings into new Rust strings and hashes each with Rust's default hasher, chosen to resist deliberately colliding keys rather than for speed; `Counter` works on the existing string objects, whose hashes Python computes once and keeps; Polars counts inside its own column and creates no Python objects at all. A list of strings is the most expensive thing to send across the border.
2. PyO3 catches the panic at the border, prints the panic message on standard error, and raises `pyo3_runtime.PanicException` with the same message (line 2). Its classes are `PanicException`, `BaseException` and `object`: it is not an `Exception`, so `except Exception` does not catch it. PyO3's source explains the choice: like `SystemExit`, it should propagate all the way up, because a panic means a bug, not a condition to handle. Validate inputs and return `Err` for anything a caller can get wrong, as `ridekit.fares` does.
3. Writing each row straight into a preallocated output with `par_chunks_mut(cols).zip(data.par_chunks(cols))` took 34 to 39 ms, against 78 to 81 ms for one Python call per row, two to two and a half times as fast on two cores (line 3). The first attempt, which gathered the rows with `flat_map_iter(...).collect()`, took 101 to 109 ms, slower than the loop: the parallel iterator cannot know the size of the result in advance, so it collects pieces and copies them together at the end. All three versions gave identical rows. Releasing the GIL is what lets the rayon threads run while Python waits; allocating the output once is what makes them fast.
4. No: pickling `ridekit.RunningStats` raised `TypeError: cannot pickle 'ridekit.RunningStats' object` (line 4). Adding `__getstate__`, which returns the three numbers that define the state, and `__setstate__`, which restores them, is enough: pickle makes a new object with the no-argument constructor and then calls `__setstate__`. The pickled object took 78 bytes and came back with the same count and mean, and four worker processes started with `spawn` returned four sets of statistics totalling 1,000,000 rides. The `module = "ridekit_exercises"` in `#[pyclass]` matters here: pickle stores the module and class name, and must be able to import the class from them.
5. pyo3-arrow's `AnyRecordBatch` accepts any object that offers a table through the PyCapsule interface; `schema.index_of("city")` finds a column by name, and each record batch holds all the columns for the same rows. A Polars DataFrame and a PyArrow table both worked, and both gave exactly the fares of `fare_arrow` (line 5). Taking the table as one argument also removes the check that two columns are chunked alike.
6. Without releasing, a call took 463 to 537 ns; releasing and retaking the lock, 515 to 605 ns (line 6). In three of the four runs releasing added 68 to 81 ns per call, and in the fourth 13 ns. Against 3 ms for a million values that is nothing, against a call on 10 values it is about a seventh: release the GIL in functions whose work takes microseconds or more.

## Interview questions

**L3. When would you rewrite part of a Python ML pipeline in Rust, and what would you try first?** First measure where the time goes; then look for a library that already does it, and vectorize with NumPy or Polars. Rust is worth it for what remains: loops whose steps depend on each other, algorithms no library offers, state kept between calls, or code that must also run outside Python. Even then, keep the interface coarse: one call per array, not per element.

**L3. What happens in Python when a PyO3 function returns `Err`, and when it panics?** An `Err(PyErr)` becomes an ordinary Python exception of the chosen type, such as `ValueError`, with its message. A panic is caught at the border and becomes `pyo3_runtime.PanicException`, which derives from `BaseException`, so `except Exception` does not catch it. Expected failures should be `Err`; a panic signals a bug.

**L4. A Rust function was 50 times faster than Python in a benchmark but changed nothing in production. Why might that be?** In production it may be called once per element from a Python loop, where the call and the argument conversions cost as much as the Python code it replaced, 70 to 95 ns per call in this chapter. Or the data may arrive as Python lists, whose conversion costs more than the work. The fix is in the interface: pass whole NumPy arrays or Arrow columns and loop in Rust. And the benchmark may have measured a step that was never the bottleneck.

**L4. What is the GIL, and when should a Rust extension release it?** The global interpreter lock lets only one thread run Python code at a time in a standard CPython process, and native code called from Python holds it unless it releases it. Release it, with PyO3's `py.detach`, around work that touches no Python objects and takes microseconds or more: other Python threads can then run, and several threads can run Rust in parallel. For very short calls, releasing costs more than it gains. The free-threaded build of CPython removes the lock, but needs extensions built for it.

**L5. How can two Python libraries exchange a DataFrame column without copying it?** Through Apache Arrow. Both agree on Arrow's columnar layout, and the Arrow PyCapsule interface, the methods `__arrow_c_array__` and `__arrow_c_stream__`, hands over pointers to the existing buffers wrapped in capsules that release them when they are no longer needed. The consumer reads the producer's memory in place, which this chapter confirmed by comparing buffer addresses.

**L5. What is `abi3`, and what are its limits?** It is CPython's stable ABI: an extension built against it with a minimum version runs on that version and every later one, so one wheel per platform replaces one per Python version. Its limits: only the stable subset of the C API is available, which is why this package needs 3.11 for the buffer protocol; it does not work on free-threaded builds; and wheels are still needed for each operating system and processor.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L3 | [PyO3 user guide](https://pyo3.rs/) | Functions, classes, modules, conversions, errors and the GIL, for the version used here. |
| L3 | [Maturin user guide](https://www.maturin.rs/) | Project layouts, building and publishing wheels, and manylinux compatibility. |
| L4 | [rust-numpy documentation](https://docs.rs/numpy/0.30.0/numpy/) | Every way to read, borrow and create NumPy arrays from Rust. |
| L4 | [PEP 703: Making the Global Interpreter Lock Optional](https://peps.python.org/pep-0703/) | Why CPython has a GIL, and what the free-threaded build changes for extensions. |
| L5 | [The Arrow PyCapsule Interface](https://arrow.apache.org/docs/format/CDataInterface/PyCapsuleInterface.html) | The protocol behind the zero-copy layer, with its methods and lifetime rules. |
| L5 | [pyo3-arrow documentation](https://docs.rs/pyo3-arrow/0.21.0/pyo3_arrow/) | Arrow arrays, tables and streams as PyO3 arguments and results. |
| L5 | [Polars expression plugins](https://docs.pola.rs/user-guide/plugins/expr_plugins/) | Adding Rust functions to Polars' own expression language with pyo3-polars. |
| L5 | [PEP 384: Defining a Stable ABI](https://peps.python.org/pep-0384/) | What the stable ABI promises, and the cost of keeping to it. |

---

[Contents](../README.md) · [Part II](README.md) · [← 2.9 The Rust ML ecosystem](09-the-rust-ml-ecosystem.md) · [2.11 Software engineering for ML →](11-software-engineering-for-ml.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
