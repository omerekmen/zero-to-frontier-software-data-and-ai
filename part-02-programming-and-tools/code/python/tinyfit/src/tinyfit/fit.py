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
