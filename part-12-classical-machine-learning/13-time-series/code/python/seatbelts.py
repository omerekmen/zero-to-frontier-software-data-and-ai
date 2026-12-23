"""Did the seat belt law of 1983 save lives? A model with a wandering level, a season, the
price of petrol, and a step at the month of the law. Writes seatbelts.csv for the chart."""

import csv

import numpy as np

from data import seatbelts
from kalman import Model, fit, run, smooth

type Array = np.ndarray


def structural(x: Array, facts: Array) -> Model:
    """States: the level, eleven of the twelve effects of the months, and one constant
    weight per column of `facts`. x: logarithms of the noise, the shocks of the level and
    the shocks of the season."""
    k = facts.shape[1]
    size = 12 + k
    see = np.zeros((len(facts), size))
    see[:, 0] = see[:, 1] = 1
    see[:, 12:] = facts
    move = np.eye(size)
    move[1, 1:12] = -1  # the effects of twelve months in a row add up to 0
    move[2:12, 1:12] = np.eye(10, 11)
    shock = np.zeros((size, size))
    shock[0, 0], shock[1, 1] = np.exp(x[1]), np.exp(x[2])
    return Model(see, move, shock, np.exp(x[0]), np.zeros(size), 1e6 * np.eye(size))


if __name__ == "__main__":
    from statsmodels.tsa.statespace.structural import UnobservedComponents

    table = seatbelts()
    y, law = np.log(table["drivers"].to_numpy(float)), table["law"].to_numpy(float)
    petrol = np.log(table["PetrolPrice"].to_numpy())
    facts = np.column_stack([petrol, law])
    first = int(np.argmax(law))
    print(f"{len(y)} months, the law from month {first + 1} on (February 1983)")
    before = table["drivers"][first - 12 : first].mean()
    after = table["drivers"][first : first + 12].mean()
    print(
        f"  mean of the 12 months before {before:,.0f}, after {after:,.0f}: {after / before - 1:.1%}"
    )

    start = np.log([0.004, 0.0005, 1e-6])
    x = fit(lambda v: structural(v, facts), y, start, 14)
    model = structural(x, facts)
    f = run(model, y)
    weight, sd = f.after[-1, 12:], np.sqrt(np.diag(f.after_cov[-1])[12:])
    print("With season, wandering level and the price of petrol:")
    print(
        f"  variances: noise {np.exp(x[0]):.5f}, level {np.exp(x[1]):.6f}, season {np.exp(x[2]):.0e}"
    )
    print(
        f"  petrol {weight[0]:.3f} +- {sd[0]:.3f}, law {weight[1]:.3f} +- {sd[1]:.3f}"
    )
    low, mid, high = np.exp(weight[1] + np.array([-1.96, 0, 1.96]) * sd[1]) - 1
    print(f"  effect of the law {mid:.1%}, 95% between {low:.1%} and {high:.1%}")
    whole = UnobservedComponents(
        y,
        "llevel",
        seasonal=12,
        exog=facts,
        mle_regression=False,
        use_exact_diffuse=True,
    )
    other = whole.fit(disp=False, method="nm", maxiter=5_000)
    print(
        "  statsmodels: petrol, law",
        other.regression_coefficients.filtered[:, -1].round(3),
    )

    # what would have happened without the law: forget everything after it
    hidden = np.where(law == 1, np.nan, y)
    plain = fit(lambda v: structural(v, petrol[:, None]), hidden, start, 13)
    quiet = structural(plain, petrol[:, None])
    g = run(quiet, hidden)
    ahead, wide = g.forecast[first:], np.sqrt(g.variance[first:])
    drivers = np.exp(y[first:])
    saved = np.exp(ahead + wide**2 / 2).sum() - drivers.sum()
    below = np.mean(y[first:] < ahead - 1.645 * wide)
    print(
        f"Forecast from January 1983: {below:.0%} of the {len(drivers)} months lie below the 90% interval"
    )
    print(
        f"  {saved:,.0f} fewer drivers killed or badly hurt in these months than expected"
    )

    # and a gap in the middle of the data
    gap = y.copy()
    gap[60:72] = np.nan
    state, _ = smooth(model, run(model, gap))
    filled = (model.see * state).sum(1)[60:72]
    print(
        f"A lost year (1974), filled in: off by {np.mean(abs(np.exp(filled - y[60:72]) - 1)):.1%} on average"
    )
    line = np.interp(np.arange(60, 72), [59, 72], [y[59], y[72]])
    print(
        f"  a straight line across the gap: off by {np.mean(abs(np.exp(line - y[60:72]) - 1)):.1%}"
    )

    state, _ = smooth(model, f)
    with open("seatbelts.csv", "w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["month", "drivers", "level", "forecast", "low", "high"])
        base = state[:, 0] + (facts * state[:, 12:]).sum(1)
        for t in range(len(y)):
            row = [1969 + t / 12, np.exp(y[t]), np.exp(base[t])]
            if t >= first:
                m, s = g.forecast[t], 1.645 * np.sqrt(g.variance[t])
                row += [np.exp(m), np.exp(m - s), np.exp(m + s)]
            else:
                row += [np.exp(y[t])] * 3
            writer.writerow([f"{row[0]:.3f}", *(f"{v:.0f}" for v in row[1:])])
