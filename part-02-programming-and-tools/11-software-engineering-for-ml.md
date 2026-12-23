# 2.11 Software engineering for ML

[Contents](../README.md) · [Part II](README.md) · [← 2.10 Python and Rust together](10-python-and-rust-together.md) · [Code](code/)

The chapters so far wrote programs to learn from: scripts that run once and print. A model that other people depend on needs more. Its results must be repeatable months later, a change to the code must not silently change its answers, bad data must be stopped before it reaches the model, and anyone on the team must be able to run every check with one command. This chapter builds a small but complete project, `ridefare`, which trains the per-city fare model on the rides of chapter [2.4](04-tabular-data-tools.md), and adds those properties one at a time: a package layout and a lockfile, tests of several kinds, data validation, run records that pin down exactly what produced a model, and an automated check that continuous integration runs on every change. The model is deliberately simple; everything around it is what a real project needs.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | The map | Name the ways ML code goes wrong that ordinary code does not, and the practice that guards against each |
| L3 | The project layout, tests for ML code | Structure an ML project as a package with a locked environment, and test transforms, models and whole runs |
| L4 | Data validation, reproducible runs | Stop bad data with explicit rules, and record everything needed to reproduce a model |
| L5 | Automation, the model as an artifact | Run every check with one command and in CI, and ship a model with its provenance |

**Prerequisites.** Chapter [2.2](02-python-for-ml.md) (functions, classes, type hints, uv), chapter [2.4](04-tabular-data-tools.md) (Polars and the ride data), and chapter [2.3](03-numpy-and-vectorization.md) for NumPy. Chapter [2.8](08-numerical-rust.md)'s least squares explains the model, which is fitted here with `np.linalg.lstsq`.

The environment: Python 3.15 managed by uv 0.13.13; the project's locked dependencies are NumPy 2.5.5 and Polars 2.2.0, with pytest 9.2.0, Hypothesis 6.173.2, pytest-cov 7.1.0, mypy 2.4.1 and ruff 0.17.7 for development; git 2.43.0. The project lives in its own directory, `ridefare/`, with its own `pyproject.toml`; the shell scripts that drive it are in `shell/`.

## [L2] The map

ML code fails in the ways all code fails, and in some of its own. The commonest, and the practice this chapter uses against each:

| What goes wrong | Typical symptom | Practice |
| --- | --- | --- |
| Code lives in notebooks with hidden state | Cells run out of order; results nobody can regenerate | A package of functions, run from the command line |
| Dependencies drift | The same code gives other numbers on a colleague's machine | A lockfile that pins every package |
| A transform is subtly wrong | The model trains, and is quietly worse | Unit tests and property-based tests of the transforms |
| The model behaves implausibly | A longer ride predicted cheaper | Behaviour tests that state what must always hold |
| The data changes | Training succeeds on garbage | Validation rules that stop the run |
| Nobody knows what produced a model | "Which data was this trained on?" | A run record: config, data checksum, code commit, versions, metrics |
| Checks are run by hand, or not at all | Failures found after release | One check script, run by continuous integration on every change |

The first five failures do not crash anything; the code runs and produces a worse model. That is the particular danger of ML code, and why its checks must look at numbers and data, not only at whether the program finishes.

## [L3] The project layout

The project is a Python package in the `src` layout, which keeps the importable code under `src/` so that tests run against the installed package rather than against whatever files happen to sit in the working directory:

```text
ridefare/
├── pyproject.toml          project metadata, dependencies, tool settings
├── uv.lock                 every package pinned, with checksums
├── configs/base.toml       the settings of a training run
├── check.sh                every check, in the order CI runs them
├── .github/workflows/ci.yml
├── src/ridefare/
│   ├── config.py           settings, read into a typed object
│   ├── data.py             loading, checksums, validation
│   ├── features.py         the design matrix
│   ├── model.py            fit, predict, save, load
│   ├── train.py            one recorded training run
│   └── cli.py              the ridefare command
└── tests/                  one test file per module, plus shared test data
```

`pyproject.toml` declares the package, its command and the settings of every tool, so that the whole team runs the same checks:

```toml
[project]
name = "ridefare"
version = "0.1.0"
description = "Chapter 2.11: a small ML project with tests, data validation and reproducible runs"
requires-python = ">=3.11"
dependencies = ["numpy>=2.2", "polars>=2.0"]

[project.scripts]
ridefare = "ridefare.cli:main"

[dependency-groups]
dev = ["hypothesis>=6.100", "mypy>=2.0", "pytest>=9.0", "pytest-cov>=7.0", "ruff>=0.16"]

[build-system]
requires = ["hatchling>=1.27"]
build-backend = "hatchling.build"

[tool.ruff]
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "N", "SIM", "PT", "RUF"]

[tool.mypy]
strict = true

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "--strict-markers"
```

`dependencies` states what the package needs, as ranges; `uv sync` resolves them, writes the exact result to `uv.lock` (22 packages here, each with its version and checksums) and installs it into `.venv`, which took 3 seconds with a warm cache. Committing the lockfile is what makes "the same environment" a fact rather than a hope: `uv sync --locked` refuses to run if the lockfile no longer matches `pyproject.toml`.

The settings of a run live in a file, not in the code, and are read into a frozen dataclass that checks them on creation, `src/ridefare/config.py`:

```python
"""Run settings, read from a TOML file into a typed, frozen object."""

import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Config:
    data: Path
    seed: int
    test_fraction: float
    max_test_rmse: float
    out_dir: Path

    def __post_init__(self) -> None:
        if not 0.0 < self.test_fraction < 1.0:
            raise ValueError(f"test_fraction must be between 0 and 1, got {self.test_fraction}")

    def as_dict(self) -> dict[str, Any]:
        return {k: str(v) if isinstance(v, Path) else v for k, v in asdict(self).items()}


def load_config(path: Path, **overrides: Any) -> Config:
    """Read a TOML file; paths in it are relative to the file. Keyword arguments override it."""
    raw = tomllib.loads(path.read_text()) | overrides
    base = path.parent
    return Config(
        data=(base / raw["data"]).resolve(),
        seed=int(raw["seed"]),
        test_fraction=float(raw["test_fraction"]),
        max_test_rmse=float(raw["max_test_rmse"]),
        out_dir=(base.parent / raw["out_dir"]).resolve(),
    )
```

and `configs/base.toml`:

```toml
# Settings for one training run. Every run records a copy of this, with the data's checksum.
data = "../../python/data/rides.csv"  # relative to this file
seed = 0
test_fraction = 0.2
max_test_rmse = 0.55   # the run fails if the model is worse than this on the test rows
out_dir = "runs"
```

The model code is split by job. `src/ridefare/features.py` builds the design matrix of chapter [2.8](08-numerical-rust.md)'s per-city fit, with the city's code taken from a Polars `Enum`, which refuses any city it does not list:

```python
"""Turning rides into the design matrix of the per-city fare model."""

import numpy as np
import polars as pl

from ridefare.data import CITIES


def design_matrix(city: pl.Series, distance_km: pl.Series) -> np.ndarray:
    """One column per city for its base fare and one per city for its price per km: row i has a
    1 in its city's base column and its distance in its city's per-km column, zeros elsewhere."""
    codes = city.cast(pl.Enum(CITIES)).to_physical().to_numpy()  # an unknown city raises
    n, k = len(codes), len(CITIES)
    x = np.zeros((n, 2 * k))
    rows = np.arange(n)
    x[rows, codes] = 1.0
    x[rows, k + codes] = distance_km.to_numpy()
    return x
```

`src/ridefare/model.py` fits by least squares, predicts, and saves the model as a small JSON document that names its own format, so that a loader can refuse a file it does not understand:

```python
"""The fare model: fit, predict, and save or load it together with its metadata."""

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from ridefare.data import CITIES

FORMAT = "ridefare-model/1"


@dataclass(frozen=True)
class FareModel:
    base: dict[str, float]
    per_km: dict[str, float]
    metadata: dict[str, str] = field(default_factory=dict)

    @classmethod
    def fit(cls, x: np.ndarray, y: np.ndarray) -> "FareModel":
        coef, *_ = np.linalg.lstsq(x, y, rcond=None)
        k = len(CITIES)
        base = dict(zip(CITIES, coef[:k].tolist(), strict=True))
        per_km = dict(zip(CITIES, coef[k:].tolist(), strict=True))
        return cls(base, per_km)

    def coefficients(self) -> np.ndarray:
        return np.array([self.base[c] for c in CITIES] + [self.per_km[c] for c in CITIES])

    def predict(self, x: np.ndarray) -> np.ndarray:
        return np.asarray(x @ self.coefficients())

    def predict_one(self, city: str, distance_km: float) -> float:
        if city not in self.base:
            raise ValueError(f"unknown city {city!r}")
        if not distance_km >= 0:  # also rejects NaN
            raise ValueError(f"distance_km must be zero or more, got {distance_km}")
        return self.base[city] + self.per_km[city] * distance_km

    def save(self, path: Path) -> None:
        doc = {
            "format": FORMAT,
            "base": self.base,
            "per_km": self.per_km,
            "metadata": self.metadata,
        }
        path.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n")

    @classmethod
    def load(cls, path: Path) -> "FareModel":
        doc = json.loads(path.read_text())
        if doc.get("format") != FORMAT:
            raise ValueError(f"{path} is not a {FORMAT} file")
        return cls(doc["base"], doc["per_km"], doc["metadata"])
```

**Reading it.** Each module does one job and can be tested alone; none reads a global variable or a hard-coded path. Settings arrive as a typed, frozen object, so a typo in the file fails at once, a test fraction of 1.5 is refused when the config is built, and nothing can change a setting halfway through a run. The model is a plain dataclass, so two models compare with `==`, which the tests use. The data loader and the training run, in `data.py` and `train.py`, are the subjects of the data validation and reproducibility layers.

## [L3] Tests for ML code

A test suite for an ML project needs four kinds of test, because ML code fails at four levels: a transform can be wrong, a model can behave implausibly, a saved model can fail to load, and a whole run can stop being repeatable. All of them run on small tables made in memory, never on the real data file, so they take under a second and run anywhere. The shared test data, `tests/conftest.py`, draws rides the way chapter [2.4](04-tabular-data-tools.md) generated them:

```python
"""Shared test data: small ride tables made in memory, so tests never need the real file."""

from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import polars as pl
import pytest

from ridefare.data import CITIES, SCHEMA

TARIFF = {
    "Lisbon": (3.25, 0.95),
    "Porto": (3.00, 0.90),
    "Madrid": (3.50, 1.10),
    "Seville": (2.90, 0.85),
    "Valencia": (3.10, 0.92),
}


def make_rides(n: int, seed: int = 0, noise: float = 0.5) -> pl.DataFrame:
    """Rides drawn like chapter 2.4's, with the same tariff, in the file's schema."""
    rng = np.random.default_rng(seed)
    city = rng.choice(CITIES, n)
    km = np.round(rng.lognormal(1.0, 0.6, n), 2)
    base = np.array([TARIFF[c][0] for c in city])
    per_km = np.array([TARIFF[c][1] for c in city])
    fare = np.round(np.maximum(base + per_km * km + rng.normal(0, noise, n), 2.5), 2)
    start = [
        datetime(2026, 1, 1) + timedelta(seconds=int(s)) for s in rng.integers(0, 86400 * 90, n)
    ]
    rating = [None if r == 0 else int(r) for r in rng.integers(0, 6, n)]
    return pl.DataFrame(
        {
            "ride_id": np.arange(n),
            "city": city,
            "start": start,
            "distance_km": km,
            "duration_min": np.round(km * 3 + 4, 1),
            "fare_eur": fare,
            "payment": rng.choice(["card", "cash"], n),
            "rating": rating,
        },
        schema=SCHEMA,
    )


@pytest.fixture
def rides() -> pl.DataFrame:
    return make_rides(2000)


@pytest.fixture
def rides_csv(tmp_path: Path, rides: pl.DataFrame) -> Path:
    path = tmp_path / "rides.csv"
    rides.write_csv(path)
    return path
```

**Property-based tests of a transform.** An example-based test checks a few inputs someone thought of. A *property-based* test states something that must hold for every input and lets a library, Hypothesis, generate hundreds of inputs, including awkward ones, looking for a counterexample. For the design matrix, three properties define correctness: each row has exactly one base column set, its per-km columns add up to its distance, and the column set is its own city's. `tests/test_features.py`:

```python
"""The design matrix has the structure the model assumes, for any input."""

import numpy as np
import polars as pl
import pytest
from hypothesis import given
from hypothesis import strategies as st

from ridefare.data import CITIES
from ridefare.features import design_matrix

cities = st.lists(st.sampled_from(CITIES), min_size=1, max_size=50)


@given(cities, st.data())
def test_each_row_has_one_city_and_its_distance(names: list[str], data: st.DataObject) -> None:
    km = data.draw(st.lists(st.floats(0, 200), min_size=len(names), max_size=len(names)))
    x = design_matrix(pl.Series(names), pl.Series(km, dtype=pl.Float64))
    k = len(CITIES)
    assert x.shape == (len(names), 2 * k)
    np.testing.assert_array_equal(x[:, :k].sum(axis=1), 1.0)  # exactly one base column per row
    np.testing.assert_array_equal(x[:, k:].sum(axis=1), km)  # the distance, once, per row
    np.testing.assert_array_equal(x[:, :k].argmax(axis=1), [CITIES.index(c) for c in names])


def test_an_unknown_city_is_an_error() -> None:
    with pytest.raises(pl.exceptions.InvalidOperationError):
        design_matrix(pl.Series(["Lisbon", "Paris"]), pl.Series([1.0, 2.0]))
```

To see what such a test is worth, `demo/test_buggy_features.py`, kept outside the suite, runs the third property against a plausible mistake: taking city codes from a Polars `Categorical`, which numbers values in the order they first appear, instead of the fixed `Enum`:

```python
"""Chapter 2.11: the property test of test_features.py, run against a plausible but wrong version.

Not part of the test suite: run it with `uv run pytest demo/` to watch Hypothesis find the bug.
"""

import numpy as np
import polars as pl
from hypothesis import given
from hypothesis import strategies as st

from ridefare.data import CITIES


def design_matrix_buggy(city: pl.Series, distance_km: pl.Series) -> np.ndarray:
    # The bug: Categorical numbers cities in the order they first appear, not in CITIES order.
    codes = city.cast(pl.Categorical).to_physical().to_numpy()
    n, k = len(codes), len(CITIES)
    x = np.zeros((n, 2 * k))
    x[np.arange(n), codes] = 1.0
    x[np.arange(n), k + codes] = distance_km.to_numpy()
    return x


@given(st.lists(st.sampled_from(CITIES), min_size=1, max_size=50))
def test_each_row_marks_its_own_city(names: list[str]) -> None:
    x = design_matrix_buggy(pl.Series(names), pl.Series([1.0] * len(names)))
    np.testing.assert_array_equal(
        x[:, : len(CITIES)].argmax(axis=1), [CITIES.index(c) for c in names]
    )
```

The end of `uv run pytest demo`, saved as `demo.out`:

```text
E        ACTUAL: array([0])
E        DESIRED: array([1])
E       Failing test case: test_each_row_marks_its_own_city(
E           names=['Porto'],
E       )
...
FAILED demo/test_buggy_features.py::test_each_row_marks_its_own_city - Assert...
1 failed in 0.33s
```

**Behaviour tests of a model, and round trips.** A model cannot be tested for exact outputs, but it can be tested for what must always hold: here, with a model trained on noisy rides, that a longer ride never costs less, for any city and any distances Hypothesis chooses. Recovering a known answer is the other strong check: trained on noiseless fares, the fit must return the tariff the data was made from. `tests/test_model.py`:

```python
"""The model recovers a known tariff, behaves sensibly, and survives saving."""

import math
from pathlib import Path

import numpy as np
import polars as pl
import pytest
from hypothesis import given
from hypothesis import strategies as st

from ridefare.data import CITIES
from ridefare.features import design_matrix
from ridefare.model import FareModel
from tests.conftest import TARIFF, make_rides


def fitted(rides: pl.DataFrame) -> FareModel:
    x = design_matrix(rides["city"], rides["distance_km"])
    return FareModel.fit(x, rides["fare_eur"].to_numpy())


def test_without_noise_the_fit_recovers_the_tariff_exactly() -> None:
    model = fitted(make_rides(500, noise=0.0).filter(pl.col("fare_eur") > 2.5))
    for city, (base, per_km) in TARIFF.items():
        assert model.base[city] == pytest.approx(base, abs=0.01)  # fares are rounded to cents
        assert model.per_km[city] == pytest.approx(per_km, abs=0.002)


MODEL = fitted(make_rides(2000))  # a model trained on noisy rides, as in real use


@given(st.sampled_from(CITIES), st.floats(0, 100), st.floats(0.01, 50))
def test_a_longer_ride_never_costs_less(city: str, km: float, extra: float) -> None:
    assert MODEL.predict_one(city, km + extra) > MODEL.predict_one(city, km)


@pytest.mark.parametrize(("city", "km"), [("Paris", 1.0), ("Porto", -1.0), ("Porto", math.nan)])
def test_bad_input_is_rejected(city: str, km: float) -> None:
    model = fitted(make_rides(200))
    with pytest.raises(ValueError, match=r"unknown city|zero or more"):
        model.predict_one(city, km)


def test_save_and_load_give_the_same_model(tmp_path: Path, rides: pl.DataFrame) -> None:
    model = fitted(rides)
    model.save(tmp_path / "m.json")
    again = FareModel.load(tmp_path / "m.json")
    assert again == model
    np.testing.assert_array_equal(again.coefficients(), model.coefficients())


def test_loading_another_file_format_fails(tmp_path: Path) -> None:
    (tmp_path / "m.json").write_text('{"weights": [1, 2]}')
    with pytest.raises(ValueError, match="not a ridefare-model/1 file"):
        FareModel.load(tmp_path / "m.json")
```

**End-to-end tests of a run.** The last file runs whole trainings on a generated CSV: the same inputs must give an identical run record, another seed a different one, and bad data or a model below the quality bar must stop the run. `tests/test_train.py`:

```python
"""A whole run: repeatable, sensitive to its inputs, and refusing bad data or a bad model."""

from pathlib import Path

import polars as pl
import pytest

from ridefare.config import Config
from ridefare.train import DataError, QualityError, run


def config(data: Path, out: Path, **changes: object) -> Config:
    values: dict[str, object] = {
        "data": data,
        "seed": 0,
        "test_fraction": 0.2,
        "max_test_rmse": 0.6,
        "out_dir": out,
    }
    return Config(**(values | changes))  # type: ignore[arg-type]


def test_the_same_inputs_give_the_same_run(rides_csv: Path, tmp_path: Path) -> None:
    first, second = run(config(rides_csv, tmp_path)), run(config(rides_csv, tmp_path))
    assert first == second
    assert (tmp_path / first["run_id"] / "model.json").exists()


def test_another_seed_gives_another_run(rides_csv: Path, tmp_path: Path) -> None:
    a, b = run(config(rides_csv, tmp_path)), run(config(rides_csv, tmp_path, seed=1))
    assert a["run_id"] != b["run_id"]
    assert a["data_sha256"] == b["data_sha256"]


def test_bad_data_stops_the_run(tmp_path: Path, rides: pl.DataFrame) -> None:
    path = tmp_path / "bad.csv"
    rides.with_columns(pl.lit(-1.0).alias("distance_km")).write_csv(path)
    with pytest.raises(DataError, match="distance_km is between 0 and 200: 2000 rows"):
        run(config(path, tmp_path))


def test_a_model_below_the_bar_is_refused(rides_csv: Path, tmp_path: Path) -> None:
    with pytest.raises(QualityError):
        run(config(rides_csv, tmp_path, max_test_rmse=0.1))


def test_a_test_fraction_outside_zero_to_one_is_refused(rides_csv: Path, tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="test_fraction"):
        config(rides_csv, tmp_path, test_fraction=1.5)
```

With `test_data.py` from the next layer and `test_cli.py` from the automation layer, `uv run pytest -v` reports (percentages removed):

```text
tests/test_cli.py::test_validate_train_predict PASSED
tests/test_cli.py::test_failures_give_exit_code_1 PASSED
tests/test_data.py::test_good_data_breaks_no_rule PASSED
tests/test_data.py::test_each_rule_catches_its_rows[city-Lisbn-city is one of the five] PASSED
tests/test_data.py::test_each_rule_catches_its_rows[distance_km--1.0-distance_km is between 0 and 200] PASSED
tests/test_data.py::test_each_rule_catches_its_rows[distance_km-None-distance_km is between 0 and 200] PASSED
tests/test_data.py::test_each_rule_catches_its_rows[fare_eur-1.0-fare_eur is at least the minimum of 2.50] PASSED
tests/test_data.py::test_each_rule_catches_its_rows[payment-crypto-payment is card or cash] PASSED
tests/test_data.py::test_each_rule_catches_its_rows[rating-7-rating is empty or 1 to 5] PASSED
tests/test_data.py::test_duplicate_ids_are_counted_on_every_copy PASSED
tests/test_features.py::test_each_row_has_one_city_and_its_distance PASSED
tests/test_features.py::test_an_unknown_city_is_an_error PASSED
tests/test_model.py::test_without_noise_the_fit_recovers_the_tariff_exactly PASSED
tests/test_model.py::test_a_longer_ride_never_costs_less PASSED
tests/test_model.py::test_bad_input_is_rejected[Paris-1.0] PASSED
tests/test_model.py::test_bad_input_is_rejected[Porto--1.0] PASSED
tests/test_model.py::test_bad_input_is_rejected[Porto-nan] PASSED
tests/test_model.py::test_save_and_load_give_the_same_model PASSED
tests/test_model.py::test_loading_another_file_format_fails PASSED
tests/test_train.py::test_the_same_inputs_give_the_same_run PASSED
tests/test_train.py::test_another_seed_gives_another_run PASSED
tests/test_train.py::test_bad_data_stops_the_run PASSED
tests/test_train.py::test_a_model_below_the_bar_is_refused PASSED
tests/test_train.py::test_a_test_fraction_outside_zero_to_one_is_refused PASSED
============================== 24 passed in 0.67s ==============================
```

**Reading it.** Twenty-four tests, two of them running a hundred generated cases each (Hypothesis's default), finished in 0.67 seconds. The demonstration shows why property tests earn their place: the buggy version passes any test whose example lists the cities in `CITIES` order, yet Hypothesis found a counterexample and shrank it to the smallest one, a single ride in Porto, which the buggy code put in Lisbon's column. A bug of this kind would not crash anything; the model would simply learn wrong prices. The test names read as statements of what the code guarantees, which is what a failing test should report. Two choices keep the suite trustworthy: no test touches the real data file or the network, and every test builds its own files in pytest's temporary directory, so tests cannot affect each other.

## [L4] Data validation

Code is checked by tests; data that arrives tomorrow is not. A rides file with negative distances or a misspelled city will train a model without any error, and the model will be worse in a way nobody notices. So the training run checks the data first, against rules written down as code. `src/ridefare/data.py` loads the CSV with an explicit schema, so a missing or retyped column fails on loading, and states the rules as Polars expressions:

```python
"""Loading the rides and checking them before any model sees them."""

import hashlib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import polars as pl

CITIES = ("Lisbon", "Porto", "Madrid", "Seville", "Valencia")
SCHEMA: dict[str, pl.DataType | type[pl.DataType]] = {
    "ride_id": pl.Int64,
    "city": pl.String,
    "start": pl.Datetime("us"),
    "distance_km": pl.Float64,
    "duration_min": pl.Float64,
    "fare_eur": pl.Float64,
    "payment": pl.String,
    "rating": pl.Int64,
}


def load_rides(path: Path) -> pl.DataFrame:
    """Read the CSV with an explicit schema, so a changed file fails here, not later."""
    return pl.read_csv(path, schema=SCHEMA)


def sha256_of(path: Path) -> str:
    """The checksum that identifies exactly which data a run used."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


@dataclass(frozen=True)
class Problem:
    rule: str
    rows: int


def validate(df: pl.DataFrame) -> list[Problem]:
    """Check every rule on every row; return the rules that some rows break, with counts."""
    rules = {
        "ride_id is unique": pl.col("ride_id").is_duplicated().not_(),
        "city is one of the five": pl.col("city").is_in(CITIES),
        "start is in the first quarter of 2026": pl.col("start").is_between(
            datetime(2026, 1, 1), datetime(2026, 4, 1), closed="left"
        ),
        "distance_km is between 0 and 200": pl.col("distance_km").is_between(0, 200, "right"),
        "duration_min is positive": pl.col("duration_min") > 0,
        "fare_eur is at least the minimum of 2.50": pl.col("fare_eur") >= 2.5,
        "payment is card or cash": pl.col("payment").is_in(["card", "cash"]),
        "rating is empty or 1 to 5": pl.col("rating").is_null() | pl.col("rating").is_between(1, 5),
    }
    # A null in a checked column fails its rule, except where the rule allows nulls.
    passed = df.select([rule.fill_null(False).alias(name) for name, rule in rules.items()])
    failing = passed.select(pl.all().not_().sum()).row(0, named=True)
    return [Problem(rule, n) for rule, n in failing.items() if n > 0]
```

Each rule is a sentence a domain expert can read and dispute, and the function reports every broken rule with a count, rather than stopping at the first. Its tests, `tests/test_data.py`, break each rule on purpose in three rows of good data and check that exactly that rule fires, with exactly that count:

```python
"""The data rules catch each kind of bad row, and pass good data."""

import polars as pl
import pytest

from ridefare.data import validate


def test_good_data_breaks_no_rule(rides: pl.DataFrame) -> None:
    assert validate(rides) == []


@pytest.mark.parametrize(
    ("column", "bad_value", "rule"),
    [
        ("city", "Lisbn", "city is one of the five"),
        ("distance_km", -1.0, "distance_km is between 0 and 200"),
        ("distance_km", None, "distance_km is between 0 and 200"),
        ("fare_eur", 1.0, "fare_eur is at least the minimum of 2.50"),
        ("payment", "crypto", "payment is card or cash"),
        ("rating", 7, "rating is empty or 1 to 5"),
    ],
)
def test_each_rule_catches_its_rows(
    rides: pl.DataFrame, column: str, bad_value: object, rule: str
) -> None:
    bad = rides.with_columns(
        pl.when(pl.int_range(pl.len()) < 3)
        .then(pl.lit(bad_value, dtype=rides.schema[column]))
        .otherwise(pl.col(column))
        .alias(column)
    )
    assert [(p.rule, p.rows) for p in validate(bad)] == [(rule, 3)]


def test_duplicate_ids_are_counted_on_every_copy(rides: pl.DataFrame) -> None:
    bad = rides.with_columns(
        pl.when(pl.col("ride_id") == 1).then(0).otherwise("ride_id").alias("ride_id")
    )
    assert [(p.rule, p.rows) for p in validate(bad)] == [("ride_id is unique", 2)]
```

On real files, `python/ch2_11_corrupt.py` makes a copy of the million rides with known faults planted in it:

```python
"""Chapter 2.11: a copy of the rides with known faults, for the data validation layer."""

import polars as pl

rides = pl.read_csv("data/rides.csv", try_parse_dates=True)
row = pl.int_range(pl.len())
bad = rides.with_columns(
    pl.when(row < 3)
    .then(-pl.col("distance_km"))
    .otherwise("distance_km")
    .alias("distance_km"),
    pl.when(row.is_between(10, 11))
    .then(pl.lit("Lisbn"))
    .otherwise("city")
    .alias("city"),
    pl.when(row == 20).then(pl.lit(21)).otherwise("ride_id").alias("ride_id"),
    pl.when(row.is_between(30, 33)).then(pl.lit(7)).otherwise("rating").alias("rating"),
    pl.when(row == 40)
    .then(pl.datetime(2025, 12, 31, 23, 59))
    .otherwise("start")
    .alias("start"),
)
bad.write_csv("data/rides_corrupt.csv")
print("planted: 3 negative distances, 2 unknown cities, 1 duplicated id (2 rows),")
print("         4 ratings of 7, 1 start before 2026")
```

Then the `ridefare validate` command runs on both files (the first lines of `session.out`, from `shell/ch2_11_session.sh`, shown in full in the next layer):

```text
$ uv run ridefare validate ../python/data/rides.csv
ok
(exit code 0)
$ uv run ridefare validate ../python/data/rides_corrupt.csv
FAIL ride_id is unique: 2 rows
FAIL city is one of the five: 2 rows
FAIL start is in the first quarter of 2026: 1 rows
FAIL distance_km is between 0 and 200: 3 rows
FAIL rating is empty or 1 to 5: 4 rows
5 rules broken
(exit code 1)
```

**Reading it.** The real data passed every rule; in the corrupted copy every planted fault was found, with exactly the planted count, and nothing else was flagged. The duplicate counts as 2 rows because both copies of the id are suspect; deciding which one to keep is a human's job. The non-zero exit code is what lets a script or a CI job stop on bad data without parsing the text. Rules like these only catch what someone thought to forbid: they guard against broken data, not against data that is valid but different from what the model was trained on, such as a new city's prices or a shift in the mix of distances. Watching for that change, called *drift*, is part of running models in production, which a later part of this guide covers. Libraries such as Pandera or Great Expectations offer the same idea with more machinery; for a project this size, a dozen expressions are enough, and readable.

## [L4] Reproducible runs

A model is reproducible when someone else, or the same person a year later, can say exactly what produced it and produce it again. Five things decide a result: the code, the data, the settings, the random choices and the library versions. A training run should record all five, and refuse to call itself a result if the data or the model fails its checks. `src/ridefare/train.py`:

```python
"""One training run: validate the data, fit, evaluate, and record everything needed to repeat it."""

import hashlib
import json
import platform
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl

from ridefare import __version__
from ridefare.config import Config
from ridefare.data import load_rides, sha256_of, validate
from ridefare.features import design_matrix
from ridefare.model import FareModel


class DataError(Exception):
    """The data broke validation rules; nothing was trained."""


class QualityError(Exception):
    """The model trained but missed the quality bar; it was not saved as a result."""


def git_commit(where: Path) -> str:
    """The commit the code came from, marked "+dirty" if tracked files have uncommitted changes."""
    try:
        head = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=where, capture_output=True, text=True
        )
        status = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            cwd=where,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return "no git"
    if head.returncode != 0:
        return "not a git repository"
    return head.stdout.strip() + ("+dirty" if status.stdout.strip() else "")


def rmse(pred: np.ndarray, y: np.ndarray) -> float:
    return float(np.sqrt(np.mean((pred - y) ** 2)))


def run(cfg: Config) -> dict[str, Any]:
    df = load_rides(cfg.data)
    problems = validate(df)
    if problems:
        raise DataError("; ".join(f"{p.rule}: {p.rows} rows" for p in problems))
    test = np.random.default_rng(cfg.seed).random(df.height) < cfg.test_fraction
    x = design_matrix(df["city"], df["distance_km"])
    y = df["fare_eur"].to_numpy()
    model = FareModel.fit(x[~test], y[~test])
    metrics = {
        "train_rmse": round(rmse(model.predict(x[~test]), y[~test]), 6),
        "test_rmse": round(rmse(model.predict(x[test]), y[test]), 6),
        "test_rows": int(test.sum()),
    }
    if metrics["test_rmse"] > cfg.max_test_rmse:
        raise QualityError(f"test RMSE {metrics['test_rmse']} > {cfg.max_test_rmse}")
    record: dict[str, Any] = {
        "config": cfg.as_dict(),
        "data_sha256": sha256_of(cfg.data),
        "code": {"ridefare": __version__, "git": git_commit(Path(__file__).parent)},
        "versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "polars": pl.__version__,
        },
        "metrics": metrics,
    }
    run_id = hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()[:12]
    out = cfg.out_dir / run_id
    out.mkdir(parents=True, exist_ok=True)
    model = FareModel(
        model.base, model.per_km, {"run_id": run_id, "data_sha256": record["data_sha256"]}
    )
    model.save(out / "model.json")
    record["run_id"] = run_id
    record["model_sha256"] = sha256_of(out / "model.json")
    (out / "run.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    return record
```

The random choice, which rides go to the test set, comes from a generator seeded by the config, never from global random state. The run's identifier is a hash of its record, so two runs get the same identifier exactly when every input and every result agrees. `src/ridefare/cli.py` puts a command line in front of it:

```python
"""The command line: ridefare validate | train | predict."""

import argparse
import json
import sys
from pathlib import Path

from ridefare.config import load_config
from ridefare.data import load_rides, validate
from ridefare.model import FareModel
from ridefare.train import DataError, QualityError, run


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ridefare")
    sub = parser.add_subparsers(dest="command", required=True)
    v = sub.add_parser("validate", help="check a rides file against the data rules")
    v.add_argument("data", type=Path)
    t = sub.add_parser("train", help="train a model from a config file")
    t.add_argument("--config", type=Path, required=True)
    t.add_argument("--seed", type=int, help="override the seed in the config")
    p = sub.add_parser("predict", help="predict one fare with a saved model")
    p.add_argument("--model", type=Path, required=True)
    p.add_argument("--city", required=True)
    p.add_argument("--km", type=float, required=True)
    args = parser.parse_args(argv)

    if args.command == "validate":
        problems = validate(load_rides(args.data))
        for problem in problems:
            print(f"FAIL {problem.rule}: {problem.rows} rows")
        print("ok" if not problems else f"{len(problems)} rules broken")
        return 1 if problems else 0
    if args.command == "train":
        overrides = {} if args.seed is None else {"seed": args.seed}
        try:
            record = run(load_config(args.config, **overrides))
        except (DataError, QualityError) as err:
            print(f"{type(err).__name__}: {err}", file=sys.stderr)
            return 1
        print(json.dumps({k: record[k] for k in ("run_id", "metrics", "data_sha256")}))
        return 0
    model = FareModel.load(args.model)
    print(f"{model.predict_one(args.city, args.km):.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

`shell/ch2_11_session.sh` runs the commands on the real data, from a clean git checkout:

```bash
#!/usr/bin/env bash
# Chapter 2.11: the ridefare command line on the real data. Run from the ridefare directory.
set -u
step() { echo "\$ $*"; "$@"; echo "(exit code $?)"; }
rm -rf runs
step uv run ridefare validate ../python/data/rides.csv
step uv run ridefare validate ../python/data/rides_corrupt.csv
step uv run ridefare train --config configs/base.toml
step uv run ridefare train --config configs/base.toml
step uv run ridefare train --config configs/base.toml --seed 1
run=$(ls -t runs | tail -1)
step uv run ridefare predict --model "runs/$run/model.json" --city Madrid --km 10
echo "\$ cat runs/$run/run.json"
cat "runs/$run/run.json"
```

Its output after the two validations of the previous layer, `session.out`:

```text
$ uv run ridefare train --config configs/base.toml
{"run_id": "d5287381a631", "metrics": {"train_rmse": 0.500257, "test_rmse": 0.49961, "test_rows": 200117}, "data_sha256": "8115506115445bdcd220ad4da520e7ac0f8f568904bc38a7070a905c91d268ce"}
(exit code 0)
$ uv run ridefare train --config configs/base.toml
{"run_id": "d5287381a631", "metrics": {"train_rmse": 0.500257, "test_rmse": 0.49961, "test_rows": 200117}, "data_sha256": "8115506115445bdcd220ad4da520e7ac0f8f568904bc38a7070a905c91d268ce"}
(exit code 0)
$ uv run ridefare train --config configs/base.toml --seed 1
{"run_id": "b65a242be2ff", "metrics": {"train_rmse": 0.500099, "test_rmse": 0.500241, "test_rows": 199915}, "data_sha256": "8115506115445bdcd220ad4da520e7ac0f8f568904bc38a7070a905c91d268ce"}
(exit code 0)
$ uv run ridefare predict --model runs/d5287381a631/model.json --city Madrid --km 10
14.51
(exit code 0)
$ cat runs/d5287381a631/run.json
{
  "code": {
    "git": "e9c28f9",
    "ridefare": "0.1.0"
  },
  "config": {
    "data": "/home/claude/part2/python/data/rides.csv",
    "max_test_rmse": 0.55,
    "out_dir": "/home/claude/part2/ridefare/runs",
    "seed": 0,
    "test_fraction": 0.2
  },
  "data_sha256": "8115506115445bdcd220ad4da520e7ac0f8f568904bc38a7070a905c91d268ce",
  "metrics": {
    "test_rmse": 0.49961,
    "test_rows": 200117,
    "train_rmse": 0.500257
  },
  "model_sha256": "016df10cdd10ed4c7b57d6e680e8c104246dede2c4c93ad2e91217ac406fa671",
  "run_id": "d5287381a631",
  "versions": {
    "numpy": "2.5.5",
    "polars": "2.2.0",
    "python": "3.15.2"
  }
}
```

**Reading it.** The two runs with the same inputs produced the same identifier, the same metrics to six decimals and the same files: rerunning is now a check, not a hope. The run with seed 1 drew a different test set, 199,915 rides instead of 200,117, and so got a slightly different model and a different identifier, from the same data, as its checksum shows. Both test errors, about 0.50 euros, match the noise the generator added, so the model has found all there is to find. Each run took 1.37 to 1.58 s over four runs, including loading and checking a million rows. The record answers the questions that come up months later: which data (the SHA-256 checksum identifies the file exactly; a renamed or edited file does not match), which code (the commit, marked `+dirty` if tracked files had uncommitted changes, which an earlier session's record caught when a committed output file had changed), which settings and which library versions.

Two limits are worth knowing. The record holds absolute paths, so the same run on another machine gets a different identifier; a larger tool would record paths relative to the project. And bit-for-bit equality held here because the computation is a single-threaded least-squares fit; with parallel reductions or a GPU, chapter [2.8](08-numerical-rust.md) showed that repeated runs can differ in the last bits, and the right check becomes agreement within a tolerance. Experiment trackers such as MLflow keep records like these in a database with a web interface; the record itself is the important part, and a JSON file per run is enough to start.

## [L5] Automation

Checks that depend on someone remembering to run them will not be run. The project keeps every check in one script, `check.sh`, which developers run before committing and continuous integration runs on every change:

```bash
#!/usr/bin/env bash
# Chapter 2.11: every check that must pass before a change is merged, in the order CI runs them.
set -euo pipefail
cd "$(dirname "$0")"
uv sync --locked --quiet               # the environment exactly as uv.lock describes it
uv run ruff format --check .           # formatting
uv run ruff check .                    # lint rules
uv run mypy src tests                  # types, in strict mode (pyproject.toml)
uv run pytest --cov=ridefare --cov-report=term-missing -q
```

The GitHub Actions workflow, `.github/workflows/ci.yml`, runs the same script on two Python versions, so that CI and a developer's machine cannot disagree about what "passing" means:

```yaml
# Chapter 2.11: run check.sh on every push and pull request, on two Python versions.
name: ci
on: [push, pull_request]
jobs:
  check:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python: ["3.11", "3.15"]  # the oldest supported and the newest
    steps:
      - uses: actions/checkout@v6
      - uses: astral-sh/setup-uv@v10.3.2  # setup-uv publishes only full version tags
        with:
          python-version: ${{ matrix.python }}
      - run: ./check.sh
```

The workflow was not run on GitHub for this guide; the script it calls was run locally. The first run of `check.sh` passed every check, and its coverage report showed the gap that passing hides:

```text
src/ridefare/cli.py           41     41     0%   3-49
TOTAL                        170     46    73%
```

No test had ever run the command line, the part users touch. `tests/test_cli.py` calls `main` as a function with the arguments a user would type, and checks exit codes and output:

```python
"""The command line, called as a function: what users type, end to end."""

from pathlib import Path

import pytest

from ridefare.cli import main


def write_config(tmp_path: Path, data: Path, max_test_rmse: float = 0.6) -> Path:
    path = tmp_path / "configs" / "run.toml"
    path.parent.mkdir()
    path.write_text(
        f'data = "{data}"\nseed = 0\ntest_fraction = 0.2\n'
        f'max_test_rmse = {max_test_rmse}\nout_dir = "runs"\n'
    )
    return path


def test_validate_train_predict(
    tmp_path: Path, rides_csv: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["validate", str(rides_csv)]) == 0
    assert capsys.readouterr().out == "ok\n"
    assert main(["train", "--config", str(write_config(tmp_path, rides_csv))]) == 0
    run_id = capsys.readouterr().out.split('"run_id": "')[1][:12]
    model = tmp_path / "runs" / run_id / "model.json"
    assert main(["predict", "--model", str(model), "--city", "Madrid", "--km", "10"]) == 0
    assert float(capsys.readouterr().out) == pytest.approx(14.5, abs=0.2)


def test_failures_give_exit_code_1(
    tmp_path: Path, rides_csv: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["train", "--config", str(write_config(tmp_path, rides_csv, 0.1))]) == 1
    assert "QualityError" in capsys.readouterr().err
    bad = tmp_path / "bad.csv"
    bad.write_text(rides_csv.read_text().replace(",Porto,", ",Oporto,"))
    assert main(["validate", str(bad)]) == 1
    assert "FAIL city is one of the five" in capsys.readouterr().out
```

The output of `./check.sh` afterwards, `check.out`:

```text
15 files already formatted
All checks passed!
Success: no issues found in 14 source files
........................                                                 [100%]
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.15.2-final-0 ________________

Name                       Stmts   Miss  Cover   Missing
--------------------------------------------------------
src/ridefare/__init__.py       1      0   100%
src/ridefare/cli.py           41      1    98%   49
src/ridefare/config.py        15      0   100%
src/ridefare/data.py          22      0   100%
src/ridefare/features.py      11      0   100%
src/ridefare/model.py         35      0   100%
src/ridefare/train.py         48      3    94%   40-41, 43
--------------------------------------------------------
TOTAL                        173      4    98%
24 passed in 0.63s
```

**Reading it.** The whole script, from checking the environment against the lockfile to the coverage report, took 1.4 to 1.7 seconds with mypy's cache warm and 6 seconds with it cold, which is what makes it realistic to run before every commit. Coverage measures which lines the tests executed, not whether they checked the right thing: the command line went from 0 to 98 percent, and the four lines still missing are the `__main__` guard and two branches of `git_commit`, for a machine without git and a directory outside a repository (exercise 6 tests them). A coverage figure is a map of what is untested, not a score to maximize. The order of the script matters too: cheap checks that fail often, formatting and lint, run first, and `set -e` stops at the first failure.

## [L5] The model as an artifact

The output of a run is not only a set of numbers but an artifact that other code will load, possibly years later, possibly in another language. The model file of the run above, `runs/d5287381a631/model.json`:

```json
{
  "base": {
    "Lisbon": 3.2502820661904237,
    "Madrid": 3.500668284926823,
    "Porto": 3.003462978430509,
    "Seville": 2.8928112616349964,
    "Valencia": 3.1032801179231773
  },
  "format": "ridefare-model/1",
  "metadata": {
    "data_sha256": "8115506115445bdcd220ad4da520e7ac0f8f568904bc38a7070a905c91d268ce",
    "run_id": "d5287381a631"
  },
  "per_km": {
    "Lisbon": 0.9498091020752015,
    "Madrid": 1.1005559178910882,
    "Porto": 0.8991511874607477,
    "Seville": 0.8513793122898777,
    "Valencia": 0.9195425063603195
  }
}
```

**Reading it.** Four properties make this a good artifact, whatever the model. It names its format and version, `ridefare-model/1`, so a loader refuses what it cannot read instead of misreading it, as the round-trip tests check; a later, incompatible layout would be `ridefare-model/2`. It carries its provenance: the run identifier leads to `run.json`, with the config, the code commit and the metrics, and the data checksum to the exact training file. It is plain, readable data, which a Rust or JavaScript service can load without Python, unlike a pickle, which can run code on loading (chapter [2.6](06-pytorch.md)). And the learned values are inspectable: the base fares and prices per km are within a few thousandths of the tariff the data was generated from (Seville's base 2.893 against 2.90, Madrid's price per km 1.1006 against 1.10). For a neural network the same principles apply with other formats, safetensors for the weights or ONNX for the whole graph, as chapter [2.9](09-the-rust-ml-ecosystem.md) showed, with the metadata kept next to them.

The package around the model ships its type information too: an empty `py.typed` file in `src/ridefare/` tells type checkers to use the package's annotations, without which code that imports `ridefare` sees untyped functions (the exercises' check script needed it under mypy's strict mode).

What this chapter leaves out belongs to running models in production, the subject of a later part of the guide: a registry that records which model version is serving, comparison of a new model against the current one before it replaces it (exercise 4 shows why), monitoring of input data for drift, and retraining on a schedule. Each of them builds on what is here: a model that can be traced to its data and code, and checks that run without anyone remembering to run them.

## Summary

- **ML code fails quietly.** Wrong transforms, implausible models, changed data and lost provenance rarely crash anything; they produce a worse model. Checks must therefore look at data and numbers, not only at whether the program finishes.
- **Layout and environment.** A package in the `src` layout, settings in a TOML file read into a frozen dataclass, and a committed `uv.lock` (22 pinned packages here) make the same code run the same way everywhere.
- **Tests of four kinds.** Property-based tests of transforms (Hypothesis shrank a plausible bug to a single ride in Porto), behaviour and known-answer tests of models, round-trip tests of saved artifacts, and end-to-end tests of runs. Twenty-four tests ran in under a second, on tables made in memory.
- **Data validation.** Rules written as Polars expressions found every fault planted in a million rides, with exact counts, and stop a run before training. They catch broken data, not valid data that has drifted.
- **Reproducible runs.** Each run records its config, the data's SHA-256, the code commit (marked when uncommitted changes exist), library versions and metrics; identical inputs gave an identical record and run identifier, and another seed gave another. A quality bar refuses to save a model that is not good enough.
- **Automation.** One script runs formatting, lint, strict types and tests with coverage in under 2 seconds once mypy's cache is warm, and CI runs the same script; coverage pointed at the untested command line.
- **Artifacts.** A model file names its format, carries its provenance and stays readable without the code that wrote it.

## Cheat sheet

| Task | How |
| --- | --- |
| Create and lock the environment | `uv sync` (writes `uv.lock`); in CI `uv sync --locked` |
| Run a command in the project's environment | `uv run ridefare train --config configs/base.toml` |
| A command-line entry point | `[project.scripts] ridefare = "ridefare.cli:main"` in `pyproject.toml` |
| Typed, checked settings | `@dataclass(frozen=True)` with `__post_init__` checks, filled from `tomllib.loads` |
| A property-based test | `@given(st.lists(st.sampled_from(CITIES)))` above a test function (Hypothesis) |
| Test data without files | a function that generates rows, plus pytest fixtures and `tmp_path` |
| A test of an expected error | `with pytest.raises(ValueError, match="unknown city"):` |
| Validation rules | Polars expressions per rule; `.fill_null(False)`, then count the failures per rule |
| Fixed column types on load | `pl.read_csv(path, schema=SCHEMA)` |
| Identify data exactly | SHA-256 of the file, read in blocks with `hashlib` |
| Record the code version | `git rev-parse --short HEAD`, plus `git status --porcelain --untracked-files=no` for uncommitted changes |
| Random but repeatable | `np.random.default_rng(cfg.seed)`, never global random state |
| A run identifier | a hash of the run record, `sha256(json.dumps(record, sort_keys=True))` |
| Every check at once | `check.sh`: `ruff format --check`, `ruff check`, `mypy` (strict), `pytest --cov` |
| Ship type information | an empty `py.typed` file in the package |

## Exercises

The answer sketches cite `python/ch2_11_exercises.py`, run inside the project's environment with `uv run --project ../ridefare python ch2_11_exercises.py`; its saved output is `ch2_11_exercises.out`. Four runs gave identical output.

**L3.**

1. A colleague proposes tightening the distance rule from 200 km to 20 km. How many rides would it flag, and are they errors?
2. Write a property-based test that saving and loading a `FareModel` gives back an equal model for any coefficients. What does Hypothesis find?

**L4.**

3. Train with seeds 0 to 9. How much does the test error move from the random split alone, and what does that mean for comparing two models?
4. Make a copy of the rides in which Madrid's price per km is 10 percent higher. Which of the project's checks notice?

**L5.**

5. Copy the project into a second directory next to the first and train there. Do the two runs get the same identifier? Why?
6. Coverage showed `git_commit` partly untested. Exercise its two missing branches: a directory outside any repository, and a machine without git.

**Answer sketches.**

1. 473 rides, 0.05 percent, are longer than 20 km; the longest is 45.72 km (line 1). Their mean fare per km, 1.120 euros, is close to the tariff's prices per km, as genuine long rides should be. They are the tail of the distance distribution, not errors, and a 20 km rule would wrongly stop every training run. A rule must encode what is impossible, not what is unusual; setting it needs a look at the data and at the domain.
2. With `st.floats()`, which includes NaN, the property fails (line 2). A NaN coefficient is written as `NaN`, which Python's json module accepts but standard JSON does not, and it loads as a new NaN, which is not equal to anything, itself included, so the loaded model compares unequal. The fix belongs in the code, not the test: refuse non-finite coefficients when fitting or saving, and keep the property for finite values (`st.floats(allow_nan=False, allow_infinity=False)`). The check uses `derandomize=True`, so that it finds the same example on every run.
3. The test RMSE ranged from 0.498682 to 0.500610 over the ten seeds, a spread of 0.0019 euros (line 3). A model that beats another by less than that on one split has not been shown to be better: compare models on the same split, or over several seeds, and treat differences below this spread as noise.
4. None of the automatic ones (line 4). The data passed every validation rule, because higher prices are valid; the test RMSE stayed at about 0.4996, because the model refits to the new prices; the run succeeded. Only comparing the new model with the previous one showed it: Madrid's price per km rose by 0.11 euros, and every other city stayed within 0.0001. A production pipeline should compare a candidate model with the one in service before replacing it, and report or hold back large changes for a person to review.
5. No: the identifiers differed while the metrics were equal (line 5), and the only config entry that differed was `out_dir`, an absolute path. The data path resolved to the same file from both copies. Absolute paths make a run's identity depend on where the project lives; recording paths relative to the project root, or leaving output locations out of the hashed record, would make the identifiers agree. This is why a reproducibility check should compare metrics and model checksums, not only identifiers.
6. In a fresh temporary directory, `git_commit` returned `'not a git repository'`; with `PATH` emptied, so that the `git` program cannot be found, it returned `'no git'`; in the project it returned the commit, with a clean status (line 6). As tests, both belong in `tests/test_train.py`, the first with pytest's `tmp_path` and the second with the `monkeypatch` fixture's `setenv("PATH", "")`, which restores the variable afterwards.

## Interview questions

**L2. Why is testing ML code harder than testing ordinary code, and what do you test instead of exact outputs?** A model's correct output is not known in advance, and the worst failures produce a worse model rather than an error. So the tests check what is known: properties of transforms that must hold for every input, behaviour the model must show (a longer ride never cheaper), known answers on data generated with known parameters, round trips of saved artifacts, and that a whole run is repeatable. Data is checked separately, by validation rules.

**L3. What does a lockfile give you that a requirements list with version ranges does not?** The exact version of every package, direct and indirect, with checksums, so that every machine and every CI run installs the same environment. Ranges allow a new release to change behaviour between two installs of the same code. With uv, `uv sync --locked` fails if the lockfile and `pyproject.toml` disagree.

**L3. What is property-based testing, and when is it worth it?** Instead of a few hand-picked examples, the test states a property that must hold for all inputs, and a library such as Hypothesis generates many inputs, including edge cases, then shrinks any failure to a minimal example. It is worth it for transforms, parsers, serialization and numerical code, where the space of inputs is large and the properties are easy to state.

**L4. A model trained last year must be reproduced. What should have been recorded?** The code version (a commit, with a note of uncommitted changes), the exact data (a checksum or an immutable snapshot), the settings, the random seeds, and the versions of the language and libraries, ideally a lockfile, plus the metrics, to check that the reproduction matches. With parallel or GPU computation, expect agreement within a tolerance rather than bit for bit.

**L4. Validation passed and the test error is fine, yet the new model is wrong for one city. How could that happen, and how do you catch it?** Validation catches impossible data, not valid data that has changed, and the test error is measured on the same changed data, so it can stay good. Catch it by comparing the candidate with the model in service, on parameters or on predictions for a fixed reference set, and by monitoring inputs for drift.

**L5. What belongs in a CI pipeline for an ML project?** Locked environment, formatting and lint, type checking, unit and property tests, end-to-end tests on small generated data, and coverage as a map of untested code, all through one script that developers run locally too. Training on the full data and comparing against the production model usually run in a separate, scheduled pipeline, because they are slower and need the real data.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L2 | [Hidden Technical Debt in Machine Learning Systems](https://papers.nips.cc/paper/5656-hidden-technical-debt-in-machine-learning-systems), Sculley and others, NeurIPS 2015 | The classic account of why ML systems decay, from data dependencies to configuration. |
| L3 | [src layout vs flat layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/), Python Packaging User Guide | Why the `src` layout makes tests import the installed package. |
| L3 | [Hypothesis documentation](https://hypothesis.readthedocs.io/) | Property-based testing in Python, from first tests to custom strategies. |
| L3 | [uv documentation](https://docs.astral.sh/uv/) | Projects, lockfiles, dependency groups and Python versions. |
| L4 | [The ML Test Score](https://research.google/pubs/the-ml-test-score-a-rubric-for-ml-production-readiness-and-technical-debt-reduction/), Breck and others, IEEE Big Data 2017 | 28 concrete tests and monitoring needs for production ML, as a checklist. |
| L5 | [pytest documentation](https://docs.pytest.org/) | Fixtures, parametrization, temporary directories and monkeypatching, used throughout this chapter. |

---

[Contents](../README.md) · [Part II](README.md) · [← 2.10 Python and Rust together](10-python-and-rust-together.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
