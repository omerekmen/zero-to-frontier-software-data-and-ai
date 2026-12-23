"""Chapter 3.3, layer 2: one city, many spellings: normalizing labels and catching the ones nobody expected."""

import difflib

import polars as pl

raw = pl.read_csv("data/dirty_rides.csv", try_parse_dates=True)
truth = pl.read_parquet("data/dirty_truth.parquet")
copies = pl.read_parquet("data/dirty_copies.parquet")
true_city = copies.join(
    truth,
    left_on="source_ride_id",
    right_on="ride_id",
    how="left",
    maintain_order="left",
)

counts = raw["city"].value_counts().sort("count", descending=True)
print(f"1. city as written: {counts.height} different values")
print("   " + ", ".join(f"{c!r} {n:,}" for c, n in counts.iter_rows()))

# 2. Normalize the form: one Unicode form, no outer spaces, one case
normalized = raw["city"].str.normalize("NFC").str.strip_chars().str.to_lowercase()
print(
    f"2. after NFC, strip and lowercase: {normalized.n_unique()} values: {sorted(normalized.unique())}"
)

# 3. Map known aliases to one canonical name; anything unmapped becomes null and is reported
CANONICAL = {
    "lisbon": "Lisbon", "lisboa": "Lisbon",
    "madrid": "Madrid",
    "porto": "Porto", "oporto": "Porto",
    "seville": "Seville", "sevilla": "Seville",
    "valencia": "Valencia", "valència": "Valencia",
}  # fmt: skip
CITIES = pl.Enum(sorted(set(CANONICAL.values())))
city = normalized.replace_strict(CANONICAL, default=None).cast(CITIES)
unmapped = normalized.filter(city.is_null()).unique().to_list()
print(f"3. mapped to {city.n_unique()} cities; values left unmapped: {unmapped}")
correct = (city.cast(pl.String) == true_city["true_city"]).sum()
print(f"   compared with the answer key: {correct:,} of {raw.height:,} correct")

# 4. The same steps on payment
PAYMENT = {"card": "card", "credit card": "card", "cash": "cash"}
payment = (
    raw["payment"]
    .str.strip_chars()
    .str.to_lowercase()
    .replace_strict(PAYMENT, default=None)
)
print(
    f"4. payment: {raw['payment'].n_unique()} values as written -> {sorted(payment.drop_nulls().unique())}"
)
print(f"   correct: {(payment == true_city['true_payment']).sum():,} of {raw.height:,}")

# 5. Next month's file brings names the table has never seen: suggest, do not guess
new_values = ["Lisbonn", "Sevila", "Coimbra", "MADRID ", "Valenica"]
print("5. new values and the closest known aliases:")
for v in new_values:
    key = v.strip().lower()
    if key in CANONICAL:
        print(f"   {v!r:<11} known: {CANONICAL[key]}")
        continue
    close = difflib.get_close_matches(key, CANONICAL.keys(), n=2, cutoff=0.75)
    ratios = [
        f"{c} ({difflib.SequenceMatcher(None, key, c).ratio():.2f})" for c in close
    ]
    print(f"   {v!r:<11} unknown; suggestions: {ratios or 'none, needs a person'}")
