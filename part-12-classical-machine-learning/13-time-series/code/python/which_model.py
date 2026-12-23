"""Which method for 3,003 series of which nobody knows anything? The forecasts were made by
m3_forecasts.py. Writes which_model.csv for the chart."""

import csv
from pathlib import Path

import numpy as np

from data import Array, Series, m3
from scores import mase, smape

PERIODS = ("YEARLY", "QUARTERLY", "MONTHLY", "OTHER")
NAMES = ("the season before", "exponential smoothing", "Theta", "ARIMA")


def scores(series: list[Series], f: Array, back: int = 0) -> tuple[Array, Array]:
    """MASE and sMAPE of every series and method. back = 1: the past without its end."""
    a, b = [], []
    for s, group in zip(series, f, strict=True):
        h = len(s.future)
        past, truth = (s.past[:-h], s.past[-h:]) if back else (s.past, s.future)
        a.append(
            [
                mase(truth, g, past, s.season if len(past) > s.season else 1)
                for g in group
            ]
        )
        b.append([smape(truth, g) for g in group])
    return np.array(a), np.array(b)


if __name__ == "__main__":
    saved = np.load(Path(__file__).parent / "m3_forecasts.npz")
    every, percent, chosen, learned = [], [], [], []
    for period in PERIODS:
        series = m3(period)
        f = saved[period.lower()][:, :, 0].astype(float)
        past = saved[period.lower() + "_holdout"][:, :, 0].astype(float)
        more = [
            f,
            f[:, 1:].mean(1, keepdims=True),
            np.median(f[:, 1:], axis=1, keepdims=True),
        ]
        a, b = scores(series, np.concatenate(more, axis=1))
        old, _ = scores(series, past, 1)
        best = old[:, 1:4].argmin(1) + 1  # the winner on the end of the past
        same = np.full_like(best, old[:, 1:4].mean(0).argmin() + 1)  # one for all
        rows = np.arange(len(series))
        every.append(a)
        percent.append(b)
        chosen.append(a[rows, best])
        learned.append(a[rows, same])
    whole, picks = np.concatenate(every), np.concatenate(chosen)
    names = [*NAMES, "average of the three", "median of the three"]
    print(f"{len(whole):,} series. MASE, by period and for all")
    print(" " * 27, *(f"{p.lower():>9s}" for p in PERIODS), "      all")
    for j, name in enumerate(names):
        parts = " ".join(f"{a[:, j].mean():9.3f}" for a in every)
        print(f"  {name:25s} {parts} {whole[:, j].mean():9.3f}")
    for name, pick in (
        ("the best one per series", chosen),
        ("the best one per period", learned),
    ):
        parts = " ".join(f"{c.mean():9.3f}" for c in pick)
        print(f"  {name:25s} {parts} {np.concatenate(pick).mean():9.3f}")
    oracle = whole[:, 1:4].min(1)
    print(f"  the best of the three, known only afterwards: {oracle.mean():.3f}")
    print("sMAPE")
    for j, name in enumerate(names):
        print(f"  {name:25s}", *(f"{b[:, j].mean():9.2f}" for b in percent))

    three = whole[:, 1:4]
    print(
        "\nHow often each one is the best of the three:",
        *(f"{v:.0%}" for v in np.bincount(three.argmin(1)) / len(three)),
    )
    order = (three < whole[:, 4:5]).sum(1)
    print("The average is better than none, one, two, all three of them in", end=" ")
    print(*(f"{np.mean(order == 3 - k):.0%}" for k in range(4)))
    print(
        f"  worse than the season before: {np.mean(whole[:, 4] > whole[:, 0]):.0%} of the series"
    )
    print(
        f"The winner on the end of the past wins again in {np.mean(picks == three.min(1)):.0%}"
    )
    rng = np.random.default_rng(0)
    print("Difference to the average of the three, with 95% ranges over the series")
    for name, value in (
        *((n, whole[:, j]) for j, n in enumerate(NAMES)),
        ("best per series", picks),
    ):
        gap = value - whole[:, 4]
        draws = gap[rng.integers(0, len(gap), (2_000, len(gap)))].mean(1)
        low, high = np.quantile(draws, [0.025, 0.975])
        print(f"  {name:22s} {gap.mean():+.3f} ({low:+.3f} to {high:+.3f})")

    with open("which_model.csv", "w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["method", *(p.lower() for p in PERIODS), "all"])
        for j, name in enumerate(names):
            writer.writerow(
                [
                    name,
                    *(f"{a[:, j].mean():.3f}" for a in every),
                    f"{whole[:, j].mean():.3f}",
                ]
            )
        writer.writerow(
            [
                "best per series",
                *(f"{c.mean():.3f}" for c in chosen),
                f"{picks.mean():.3f}",
            ]
        )
