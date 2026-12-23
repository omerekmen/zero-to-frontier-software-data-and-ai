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
