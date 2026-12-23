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
