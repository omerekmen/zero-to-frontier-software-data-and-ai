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
