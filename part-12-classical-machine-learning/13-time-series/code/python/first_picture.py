"""The first picture of the chapter: airline passengers, the last two years hidden.
Writes first_picture.csv."""

import csv

import numpy as np

from arima import fit
from data import air

if __name__ == "__main__":
    y = air()
    known, h = len(y) - 24, 24
    model = fit(np.log(y[:known]), ((0, 1, 1), (0, 1, 1)), 12)
    mean, sd = model.forecast(h)
    middle = np.exp(mean)
    low, high = np.exp(mean - 1.96 * sd), np.exp(mean + 1.96 * sd)
    truth = y[known:]
    print(
        "Airline passengers per month in thousands, 1949 to 1960; known until the end of 1958"
    )
    print(f"  the forecast is off by {np.mean(abs(middle / truth - 1)):.1%} on average")
    print(
        f"  inside the 95% range: {np.sum((low < truth) & (truth < high))} of {h} months"
    )
    for name, k in (("January 1959", 0), ("July 1959", 6), ("July 1960", 18)):
        print(
            f"  {name}: {middle[k]:.0f}, between {low[k]:.0f} and {high[k]:.0f}; it was {truth[k]:.0f}"
        )
    with open("first_picture.csv", "w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["month", "passengers", "forecast", "low", "high"])
        for t, value in enumerate(y):
            k = t - known
            row = (middle[k], low[k], high[k]) if k >= 0 else (value,) * 3
            writer.writerow(
                [f"{1949 + t / 12:.3f}", *(f"{v:.1f}" for v in (value, *row))]
            )
