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
