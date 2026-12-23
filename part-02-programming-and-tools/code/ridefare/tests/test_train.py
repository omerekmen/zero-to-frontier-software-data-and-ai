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
