"""Chapter 3.3, layer 3: why a value is missing decides what you may do about it."""

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.model_selection import cross_val_score  # type: ignore[import-untyped]
from sklearn.pipeline import make_pipeline  # type: ignore[import-untyped]
from sklearn.preprocessing import StandardScaler  # type: ignore[import-untyped]

copies = pl.read_parquet("data/dirty_copies.parquet")
truth = pl.read_parquet("data/dirty_truth.parquet")
errors = pl.any_horizontal(
    "unit_duration", "hours_duration", "gps_distance", "sentinel_fare"
)
rides = (
    pl.concat(
        [pl.read_csv("data/dirty_rides.csv", try_parse_dates=True), copies],
        how="horizontal",
    )
    .filter(pl.col("copy_kind") == "original")
    .join(truth, on="ride_id", how="left")
    # the errors of the previous layer, removed with the answer key to isolate this one
    .filter(~errors)
    .with_columns(payment=pl.col("true_payment"), city=pl.col("true_city"))
)
print(f"1. {rides.height:,} rides; missing values:")
for col in ["distance_km", "duration_min", "rating"]:
    print(
        f"   {col:<13} {rides[col].null_count():>6,} ({rides[col].null_count() / rides.height:.1%})"
    )

# 2. Does missingness depend on anything we can see?
rates = rides.group_by("payment").agg(
    pl.col("distance_km", "duration_min", "rating").is_null().mean().round(4),
    n=pl.len(),
)
print("2. share missing, by payment method:")
with pl.Config(tbl_hide_dataframe_shape=True, tbl_hide_column_data_types=True):
    print(rates.sort("payment"))

# 3. The answer key shows what the data cannot: missing ratings depend on the rating itself
by_true = (
    rides.group_by("true_rating")
    .agg(missing=pl.col("rating").is_null().mean().round(3))
    .sort("true_rating")
)
print(f"3. share of ratings missing, by the true rating: {dict(by_true.iter_rows())}")
observed, true_mean = float(rides["rating"].mean()), float(rides["true_rating"].mean())  # type: ignore[arg-type]
hidden = float(rides.filter(pl.col("rating").is_null())["true_rating"].mean())  # type: ignore[arg-type]
print(
    f"   mean of the ratings we have {observed:.4f}; true mean {true_mean:.4f}; true mean of the missing ones {hidden:.4f}"
)
print(
    f"   filling the gaps with the observed mean leaves the mean at {rides['rating'].fill_null(observed).to_numpy().mean():.4f}"
)

# 4. Duration is missing for a reason we can see (payment); compare ways of filling it
missing = rides["duration_min"].is_null()
known = rides.filter(~missing)
slope = {
    c: np.polyfit(g["distance_km"], g["duration_min"], 1)
    for (c,), g in known.drop_nulls("distance_km").group_by("city")
}
fills = {
    "overall mean": rides.select(
        pl.col("duration_min").fill_null(pl.col("duration_min").mean())
    ).to_series(),
    "median by city": rides.select(
        pl.col("duration_min").fill_null(pl.col("duration_min").median().over("city"))
    ).to_series(),
    "line on distance": rides.select(
        pl.col("duration_min").fill_null(
            pl.struct("city", "distance_km").map_elements(
                lambda r: (
                    float(np.polyval(slope[r["city"]], r["distance_km"]))
                    if r["distance_km"] is not None
                    else None
                ),
                return_dtype=pl.Float64,
            )
        )
    ).to_series(),
}
truth_missing = rides.filter(missing)["true_duration_min"].to_numpy()
corr_true = np.corrcoef(rides["true_distance_km"], rides["true_duration_min"])[0, 1]
print(
    f"4. {missing.sum():,} durations filled three ways; true sd {rides['true_duration_min'].std():.2f}, true correlation with distance {corr_true:.3f}"
)
for name, filled in fills.items():
    est = filled.filter(missing).to_numpy()
    ok = ~np.isnan(est)
    rmse = np.sqrt(np.mean((est[ok] - truth_missing[ok]) ** 2))
    both = rides.select(pl.col("distance_km"), d=filled).drop_nulls()
    corr = np.corrcoef(both["distance_km"], both["d"])[0, 1]
    print(
        f"   {name:<17} error (RMSE) {rmse:5.2f} min; filled column sd {filled.std():.2f}, correlation {corr:.3f}; left empty {int((~ok).sum())}"
    )

# 5. Penguins: real data, two kinds of gap
penguins = pl.read_csv("data/penguins.csv")
MEASURES = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
measured = penguins.drop_nulls(MEASURES)
print(
    f"5. penguins: {penguins.height} rows; {penguins.height - measured.height} with no measurements at all, dropped"
)
features = pl.concat(
    [measured.select(MEASURES), measured["species"].to_dummies(drop_first=True)],
    how="horizontal",
)
known_sex = measured["sex"].is_not_null().to_numpy()
X, y = features.to_numpy(), (measured["sex"] == "MALE").fill_null(False).to_numpy()
model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
acc = cross_val_score(model, X[known_sex], y[known_sex], cv=5)
print(
    f"   predicting sex from measurements and species: accuracy {acc.mean():.3f} (5 folds, {acc.min():.3f} to {acc.max():.3f})"
)
model.fit(X[known_sex], y[known_sex])
p_male = model.predict_proba(X[~known_sex])[:, 1]
gaps = (
    measured.filter(~pl.Series(known_sex))
    .select("species", "body_mass_g")
    .with_columns(p_male=np.round(p_male, 3))
)
print(
    f"   the {gaps.height} penguins with no recorded sex: "
    + "; ".join(f"{s} {m} g p(male)={p}" for s, m, p in gaps.iter_rows())
)
