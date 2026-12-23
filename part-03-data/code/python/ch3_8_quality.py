"""Chapter 3.8, layer 5: checks on each day's batch of rides, and the incidents they catch."""

from datetime import date, timedelta

import numpy as np
import polars as pl

rides = pl.read_parquet("data/rides.parquet")
CONTRACT = dict(rides.schema)  # the agreed columns and types
CHECKS = ["schema", "volume", "unique", "nulls", "ranges", "dates", "cities", "drift"]
rng = np.random.default_rng(5)


def batch_for(day: date) -> pl.DataFrame:
    return rides.filter(pl.col("start").dt.date() == day).sort("start")


def incident(n: int, day: date, df: pl.DataFrame) -> tuple[str, pl.DataFrame]:
    """What goes wrong on some days; returns a description and the damaged batch."""
    match n:
        case 21:
            card = pl.col("payment") == "card"
            return "card and cash swapped", df.with_columns(
                payment=pl.when(card).then(pl.lit("cash")).otherwise(pl.lit("card"))
            )
        case 35:
            return "loaded twice", pl.concat([df, df])
        case 42:
            return "distance sent in miles", df.with_columns(
                (pl.col("distance_km") / 1.609344).round(2)
            )
        case 49:
            return "Seville feed down", df.filter(pl.col("city") != "Seville")
        case 56:
            lost = pl.Series(rng.random(len(df)) < 0.3)
            return "30% of fares lost", df.with_columns(
                fare_eur=pl.when(lost).then(None).otherwise("fare_eur")
            )
        case 63:
            return "column renamed", df.rename({"fare_eur": "fare"})
        case 70:
            return "yesterday re-sent", batch_for(day - timedelta(days=1))
        case 77:
            madrid = pl.col("city") == "Madrid"
            return "Madrid prices up 10%", df.with_columns(
                fare_eur=pl.when(madrid)
                .then(pl.col("fare_eur") * 1.1)
                .otherwise("fare_eur")
            )
        case 84:
            return "clock one hour ahead", df.with_columns(
                pl.col("start") + pl.duration(hours=1)
            )
        case 88:
            swap = pl.Series(rng.random(len(df)) < 0.02)
            return "fare and distance swapped in 2%", df.with_columns(
                distance_km=pl.when(swap).then("fare_eur").otherwise("distance_km"),
                fare_eur=pl.when(swap).then("distance_km").otherwise("fare_eur"),
            )
    return "", df


def run_checks(
    df: pl.DataFrame, day: date, past: list[pl.DataFrame], seen: pl.Series
) -> set[str]:
    """The names of the checks that fire, judged against the last 14 accepted batches."""
    if dict(df.schema) != CONTRACT:
        return {"schema"}  # nothing else can be trusted
    fired = set()
    if abs(len(df) / np.median([len(p) for p in past]) - 1) > 0.05:
        fired.add("volume")
    if df["ride_id"].n_unique() < len(df) or df["ride_id"].is_in(seen.implode()).any():
        fired.add("unique")
    for col in df.columns:
        usual = max(p[col].null_count() / len(p) for p in past)
        if df[col].null_count() / len(df) > usual + 0.02:
            fired.add("nulls")
    bad = (
        ~pl.col("distance_km").is_between(0.01, 200)
        | ~pl.col("duration_min").is_between(0.1, 600)
        | ~pl.col("fare_eur").is_between(2.5, 500)
        | ~pl.col("rating").is_between(1, 5)
    )
    if df.select(bad.fill_null(False).any()).item():
        fired.add("ranges")
    if (df["start"].dt.date() != day).any():
        fired.add("dates")
    share = df["city"].value_counts(normalize=True)
    usual_share = pl.concat(past)["city"].value_counts(normalize=True)
    both = usual_share.join(share, on="city", how="left", suffix="_now").fill_null(0)
    gap = (both["proportion"] - both["proportion_now"]).abs().to_numpy()
    if gap.max() > 0.05:
        fired.add("cities")
    for col in ["distance_km", "fare_eur"]:
        means = np.array([p[col].to_numpy().mean() for p in past])
        if abs(df[col].to_numpy().mean() - means.mean()) > 4 * means.std():
            fired.add("drift")
    return fired


accepted: list[pl.DataFrame] = []
seen = pl.Series("ride_id", [], dtype=pl.Int64)
false_alarms = {c: 0 for c in CHECKS}
normal_days = 0
print("1. checks that fire on the days with an incident:")
for n in range(1, 91):
    day = date(2026, 1, 1) + timedelta(days=n - 1)
    what, batch = incident(n, day, batch_for(day))
    if len(accepted) >= 14:
        fired = run_checks(batch, day, accepted[-14:], seen)
        if what:
            names = ", ".join(c for c in CHECKS if c in fired) or "none"
            print(f"   day {n:2d}  {what:<32} {names}")
        else:
            normal_days += 1
            for c in fired:
                false_alarms[c] += 1
        if fired:
            continue  # the batch is held back for a person to look at
    accepted.append(batch)
    seen = pl.concat([seen, batch["ride_id"]])
print(f"2. false alarms on {normal_days} normal days:")
print("   " + "  ".join(f"{c} {false_alarms[c]}" for c in CHECKS))
