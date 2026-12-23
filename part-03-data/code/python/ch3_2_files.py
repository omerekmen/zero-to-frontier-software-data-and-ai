"""Chapter 3.2, layer 1: reading files correctly: a messy CSV, nested JSON, and what each format keeps."""

import io
from pathlib import Path

import polars as pl

# 1. A CSV as many real systems export it: semicolons, decimal commas, Windows-1252 text, quotes inside fields
MESSY = (
    '"id";"city";"date";"fare";"note"\r\n'
    '1;"Málaga";"03/02/2026";"12,50";"ok"\r\n'
    '2;"Porto";"04/02/2026";"8,20";"said ""thanks"""\r\n'
    '3;"A Coruña";"05/02/2026";"NA";"line one\r\nline two"\r\n'
    '4;"Sevilla";"06/02/2026";"1.204,75";"price; with a semicolon"\r\n'
    '5;"Lisboa";"-";"9,90";""\r\n'
)
path = Path("data/messy.csv")
path.write_bytes(MESSY.encode("cp1252"))
raw = path.read_bytes()
print(
    f"1. messy.csv: {len(raw)} bytes; byte for 'á' is {raw[raw.index(b'M') + 1]} (UTF-8 would use 2 bytes)"
)
for label, kwargs in [
    ("defaults", {}),
    ("encoding='utf8-lossy'", {"encoding": "utf8-lossy"}),
]:
    try:
        pl.read_csv(path, **kwargs)  # type: ignore[arg-type]
    except pl.exceptions.ComputeError as e:
        print(f"   read_csv with {label}: {type(e).__name__}: {str(e).splitlines()[0]}")

# A CSV file does not record its encoding; this one was written as Windows-1252
text = raw.decode("cp1252")
good = pl.read_csv(
    io.StringIO(text),
    separator=";",
    null_values=["NA", "-", ""],
    # parse fares by hand: '1.204,75' has a thousands separator as well as a decimal comma
    schema_overrides={"fare": pl.String},
).with_columns(
    pl.col("date").str.to_date("%d/%m/%Y"),
    pl.col("fare")
    .str.replace_all(".", "", literal=True)
    .str.replace(",", ".")
    .cast(pl.Float64),
)
print(f"2. read correctly: {good.height} rows, schema {dict(good.schema)}")
with pl.Config(tbl_rows=10, fmt_str_lengths=30, tbl_hide_dataframe_shape=True):
    print(good)

# 3. JSON keeps nesting that a table has to flatten
records = [
    {"ride": 1, "driver": {"id": "d7", "years": 4}, "stops": ["Rossio", "Baixa"]},
    {"ride": 2, "driver": {"id": "d2", "years": 11}, "stops": ["Ribeira"]},
    {
        "ride": 3,
        "driver": {"id": "d7", "years": 4},
        "stops": ["Trindade", "Bolhão", "Campanhã", "Aliados"],
    },
]
nested = pl.DataFrame(records)
nested.write_ndjson("data/rides_sample.jsonl")
back = pl.read_ndjson("data/rides_sample.jsonl")
print(f"3. JSON Lines read back: {dict(back.schema)}")
flat = back.unnest("driver").explode("stops")
print(
    f"   unnest driver, explode stops: {back.height} rows -> {flat.height} rows, columns {flat.columns}"
)

# 4. What survives a round trip through each format
sample = (
    pl.read_parquet("data/rides.parquet", n_rows=5)
    .select("ride_id", "city", "start", "fare_eur", "rating")
    .with_columns(
        pl.col("city").cast(
            pl.Enum(["Lisbon", "Madrid", "Porto", "Seville", "Valencia"])
        ),
        pl.col("rating").cast(pl.Int8),
    )
)
sample.write_csv("data/sample.csv")
sample.write_parquet("data/sample.parquet")
sample.write_ndjson("data/sample.jsonl")
print("4. types after a round trip:")
print(
    f"   {'column':<9} {'written':<10} {'CSV':<10} {'JSON Lines':<10} {'Parquet':<10}"
)
csv_back = pl.read_csv("data/sample.csv")
json_back = pl.read_ndjson("data/sample.jsonl")
pq_back = pl.read_parquet("data/sample.parquet")
for col in sample.columns:
    names = [
        type(df[col].dtype).__name__ for df in (sample, csv_back, json_back, pq_back)
    ]
    print(f"   {col:<9} " + " ".join(f"{n:<10}" for n in names))

# 5. The same million rides in three formats
rides = pl.read_parquet("data/rides.parquet")
rides.write_ndjson("data/rides.jsonl")
print("5. the same million rides on disk:")
for name in ("rides.csv", "rides.jsonl", "rides.parquet"):
    print(f"   {name:<14} {Path('data', name).stat().st_size / 1e6:6.1f} MB")
with Path("data/rides.jsonl").open() as f:
    print(f"   first JSON line: {f.readline().strip()}")
Path("data/rides.jsonl").unlink()  # 150 MB of repeated keys; not needed again
