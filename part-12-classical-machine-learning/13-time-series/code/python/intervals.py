"""Do 95% intervals hold 95%? The intervals of three automatic methods on the M3 series, and
a repair with the errors that the same method made on the end of the past. Writes
intervals.csv for the chart."""

import csv
from pathlib import Path

import numpy as np

from data import Array, Series, m3

PERIODS = ("YEARLY", "QUARTERLY", "MONTHLY", "OTHER")
NAMES = ("exponential smoothing", "Theta", "ARIMA")


def widths(
    series: list[Series], f: Array, back: bool
) -> tuple[Array, Array, Array, Array]:
    """For every series, method and step: the truth, the mean, and the half width of the 80%
    and the 95% interval."""
    h = len(series[0].future)
    truth = np.stack([s.past[-h:] if back else s.future for s in series])[:, None]
    f = f[:, 1:].astype(float)
    return (
        truth,
        f[:, :, 0],
        (f[:, :, 2] - f[:, :, 1]) / 2,
        (f[:, :, 4] - f[:, :, 3]) / 2,
    )


if __name__ == "__main__":
    saved = np.load(Path(__file__).parent / "m3_forecasts.npz")
    print("Share of the true values inside the interval, over all steps")
    print(
        "  period     method                   80%     95%   | repaired: 80%     95%   width"
    )
    lines = {}
    for period in PERIODS:
        series = m3(period)
        truth, mean, w80, w95 = widths(series, saved[period.lower()], False)
        old, guess, o80, o95 = widths(series, saved[period.lower() + "_holdout"], True)
        for j, name in enumerate(NAMES):
            miss = abs(truth[:, 0] - mean[:, j])
            inside = [np.mean(miss <= w[:, j]) for w in (w80, w95)]
            # how many times too short was each interval on the end of the past?
            fixed, factor = [], []
            for level, wide, before in ((0.8, w80, o80), (0.95, w95, o95)):
                ratio = abs(old[:, 0] - guess[:, j]) / np.maximum(before[:, j], 1e-9)
                k = np.quantile(ratio, level, axis=0)  # one factor per step ahead
                fixed.append(np.mean(miss <= k * wide[:, j]))
                factor.append(k.mean())
            print(
                f"  {period.lower():10s} {name:22s} {inside[0]:6.1%}  {inside[1]:6.1%}   |"
                f"           {fixed[0]:6.1%}  {fixed[1]:6.1%}   x {factor[1]:.2f}"
            )
            if period == "MONTHLY":
                lines[name] = np.mean(miss <= w95[:, j], axis=0)
        if period == "MONTHLY":
            ratio = abs(old[:, 0] - guess[:, 0]) / np.maximum(o95[:, 0], 1e-9)
            k = np.quantile(ratio, 0.95, axis=0)
            lines["repaired"] = np.mean(
                abs(truth[:, 0] - mean[:, 0]) <= k * w95[:, 0], axis=0
            )
    print("\nMonthly series, 95% intervals, by step ahead")
    for name, line in lines.items():
        print(f"  {name:22s}", *(f"{v:.0%}" for v in line))
    with open("intervals.csv", "w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["step", "smoothing", "theta", "arima", "repaired"])
        for h in range(18):
            writer.writerow([h + 1, *(f"{line[h]:.4f}" for line in lines.values())])
