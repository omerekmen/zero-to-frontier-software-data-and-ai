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
