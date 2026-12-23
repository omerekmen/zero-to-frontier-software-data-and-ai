"""Chapter 3.3: computes the answers that the exercise sketches quote, and compares the Rust and Python cleaners."""

import numpy as np
import polars as pl

copies = pl.read_parquet("data/dirty_copies.parquet")
truth = pl.read_parquet("data/dirty_truth.parquet")
clean = pl.read_parquet("data/clean_rides.parquet").join(
    truth, on="ride_id", how="left"
)

# L2.1 A second source's labels for sex
SEX = {"male": "male", "m": "male", "female": "female", "f": "female", "unknown": None}
values = pl.Series(["MALE", "f", "Male", "female", "unknown", "FEMALE", "M"])
mapped = (
    values.str.strip_chars()
    .str.to_lowercase()
    .replace_strict(SEX)
    .cast(pl.Enum(["female", "male"]))
)
print("L2.1", dict(zip(values, mapped, strict=True)))
try:
    pl.Series(["x"]).str.to_lowercase().replace_strict(SEX)
except pl.exceptions.InvalidOperationError as e:
    print(f"     an unknown value stops the run: {type(e).__name__}")

# L2.2 Wider windows catch genuine rides that happen to match
raw = pl.concat(
    [pl.read_csv("data/dirty_rides.csv", try_parse_dates=True), copies],
    how="horizontal",
)
dedup = clean.select(
    "ride_id", "city", "start", "distance_km", "fare_eur", "payment"
).join(
    copies.filter(pl.col("copy_kind") == "original").select(
        pl.col("source_ride_id").alias("ride_id")
    ),
    on="ride_id",
)
keys = ["city", "distance_km", "fare_eur", "payment"]
gap = dedup.sort("start").with_columns(
    gap_s=pl.col("start").diff().dt.total_seconds().over(keys, order_by="start")
)
for window in [60, 600, 3600, 86400]:
    print(
        f"L2.2 window {window:>6} s: genuine rides that would be flagged {(gap['gap_s'] <= window).sum():>5}"
    )

# L2.3 The IQR rule on fare, per city instead of overall
fares = raw.filter(pl.col("copy_kind") == "original").join(truth, on="ride_id")
q = pl.col("fare_eur").quantile
fence = (pl.col("fare_eur") < q(0.25) - 1.5 * (q(0.75) - q(0.25))) | (
    pl.col("fare_eur") > q(0.75) + 1.5 * (q(0.75) - q(0.25))
)
for name, flag in [("overall", fence), ("per city", fence.over("true_city"))]:
    f = fares.select(flagged=flag, bad=pl.col("sentinel_fare"))
    hit, n = int((f["flagged"] & f["bad"]).sum()), int(f["flagged"].sum())
    print(f"L2.3 IQR {name:<8} flagged {n:>5,}, right {hit}, precision {hit / n:.3f}")

# L3.4 Stochastic regression imputation of duration
rng = np.random.default_rng(0)
dist, dur = clean["distance_km"].to_numpy(), clean["duration_min"].to_numpy()
true_dist, true_dur = (
    clean["true_distance_km"].to_numpy(),
    clean["true_duration_min"].to_numpy(),
)
ok = ~np.isnan(dist) & ~np.isnan(dur)
coef = np.polyfit(dist[ok], dur[ok], 1)
resid_sd = float(np.std(dur[ok] - np.polyval(coef, dist[ok])))
need = np.isnan(dur) & ~np.isnan(dist)
pred = np.polyval(coef, dist[need])
for name, est in {
    "line": pred,
    "line + noise": pred + rng.normal(0, resid_sd, pred.size),
}.items():
    col = dur.copy()
    col[need] = est
    keep = ~np.isnan(col) & ~np.isnan(
        dist
    )  # rides with no distance hold 6 errors nothing could repair
    r = np.corrcoef(dist[keep], col[keep])[0, 1]
    rmse = np.sqrt(np.mean((est - true_dur[need]) ** 2))
    print(
        f"L3.4 {name:<13} RMSE {rmse:.2f} min, sd of column {np.std(col[keep]):.3f}, correlation {r:.4f}"
    )
same = ~np.isnan(dist)
r_true = np.corrcoef(true_dist[same], true_dur[same])[0, 1]
print(
    f"     truth, same rides: sd {np.std(true_dur[same]):.3f}, correlation {r_true:.4f}; residual sd {resid_sd:.2f}"
)

# L3.5 A follow-up survey of 10% of the riders who gave no rating
rating = clean["rating"].cast(pl.Float64).to_numpy()
true_rating = clean["true_rating"].to_numpy()
gone = np.flatnonzero(np.isnan(rating))
asked = np.random.default_rng(1).choice(gone, size=gone.size // 10, replace=False)
n_obs, n_miss = int((~np.isnan(rating)).sum()), gone.size
est = (n_obs * np.nanmean(rating) + n_miss * true_rating[asked].mean()) / rating.size
print(
    f"L3.5 survey of {asked.size:,} riders: their mean {true_rating[asked].mean():.3f};"
    f" corrected estimate {est:.4f}; truth {true_rating.mean():.4f}"
)

# L3.6 A data-quality alert: stop if more than 1% of fares had to be removed
share = clean["fare_eur"].null_count() / clean.height
print(
    f"L3.6 fares set to missing: {share:.2%} -> {'stop' if share > 0.01 else 'continue'}"
)
worse = clean.with_columns(
    fare_eur=pl.when(pl.int_range(pl.len()) % 20 == 0)
    .then(None)
    .otherwise(pl.col("fare_eur"))
)
share = worse["fare_eur"].null_count() / worse.height
print(
    f"     with one fare in 20 unknown: {share:.2%} -> {'stop' if share > 0.01 else 'continue'}"
)

# Cross-check: the Rust cleaner's output against the Python cleaner's
rust = pl.read_csv("data/clean_rides_rust.csv", try_parse_dates=True)
py = pl.read_parquet("data/clean_rides.parquet")
same_ids = rust["ride_id"].equals(py["ride_id"])
worst = max(
    float(
        np.nanmax(
            np.abs(
                rust[c].cast(pl.Float64).to_numpy() - py[c].cast(pl.Float64).to_numpy()
            )
        )
    )
    for c in ["distance_km", "duration_min", "fare_eur", "rating"]
)
nulls = all(
    (rust[c].is_null() == py[c].is_null()).all()
    for c in ["distance_km", "duration_min", "fare_eur", "rating"]
)
labels = (rust["city"] == py["city"].cast(pl.String)).all() and (
    rust["payment"] == py["payment"].cast(pl.String)
).all()
print(
    f"Rust vs Python: same {rust.height:,} ride_ids {same_ids}; same labels {labels}; same gaps {nulls}; largest difference {worst:.1e}"
)
