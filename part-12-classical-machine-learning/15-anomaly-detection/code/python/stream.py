"""The taxis once more, without looking ahead: every half hour against the same half hour of the
last eight weeks. Then single alarms become incidents."""

import numpy as np
import pandas as pd

import data

type Array = np.ndarray

WEEK, LIMIT = 7 * 48, 4.0


def surprise(x: Array, steps: int) -> Array:
    """The logarithm of value / usual, averaged over the last steps, in units of its own usual
    size over the last four weeks."""
    past = [np.r_[np.full(k * WEEK, np.nan), x[: -k * WEEK]] for k in range(1, 9)]
    ratio = pd.Series(np.log(x / np.median(past, axis=0))).rolling(steps).mean()
    size = 1.4826 * ratio.abs().rolling(4 * WEEK, min_periods=WEEK).median().shift(1)
    return (ratio / size).to_numpy()


def incidents(alarm: Array, gap: int = 48) -> list[Array]:
    """Alarms with less than a day between them belong together."""
    places = np.flatnonzero(alarm)
    return np.split(places, np.flatnonzero(np.diff(places) > gap) + 1)


if __name__ == "__main__":
    rides = data.taxis()
    x, time = rides["value"].to_numpy(float), rides["timestamp"]
    for steps in (1, 2, 4, 8, 16):
        z = surprise(x, steps)
        alarm = np.abs(z) > LIMIT
        found = incidents(alarm)
        print(f"mean over {steps / 2:3} hours: {alarm.sum()} alarms", end="")
        print(f" in {np.isfinite(z).sum():,} half hours, {len(found)} incidents")
        if steps == 8:
            keep, score = found, z
    print("\nthe incidents with the mean over 4 hours")
    for places in keep:
        start, end = time[places[0]], time[places[-1]]
        way = "more" if score[places].mean() > 0 else "fewer"
        print(f"  {start:%a %d %b %H:%M} to {end:%a %d %b %H:%M}", end="")
        largest = np.abs(score[places]).max()
        print(f"  {len(places):4} alarms, {way} passengers, up to {largest:.0f}")
    pd.DataFrame({"score": score[np.isfinite(score)]}).round(3).to_csv("stream.csv")
