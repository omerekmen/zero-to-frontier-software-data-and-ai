"""Chapter 3.2, layer 2: getting data from web APIs: a real JSON API with caching, then pagination and retries."""

import json
import re
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import polars as pl

# 1. PyPI's JSON index API: every file ever published for a package, with upload times
URL = "https://pypi.org/simple/polars/"
CACHE, ETAG = Path("data/pypi_polars.json"), Path("data/pypi_polars.etag")
HEADERS = {
    "Accept": "application/vnd.pypi.simple.v1+json",
    "User-Agent": "ai-ml-guide-ch3.2",
}

request = urllib.request.Request(URL, headers=HEADERS)
if CACHE.exists() and ETAG.exists():
    # "Send the body only if it changed since the version with this ETag"
    request.add_header("If-None-Match", ETAG.read_text())
try:
    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read()
        CACHE.write_bytes(body)
        ETAG.write_text(response.headers["ETag"])
        print(
            f"1. GET {URL} -> {response.status}, {len(body):,} bytes, saved to {CACHE}"
        )
except urllib.error.HTTPError as e:
    if e.code != 304:
        raise
    print(f"1. GET {URL} -> 304 Not Modified; using the cached copy")

index = json.loads(CACHE.read_bytes())
CUTOFF = datetime(2026, 12, 1)  # fixed, so that reruns count the same files
files = (
    pl.DataFrame(
        [
            {
                "filename": f["filename"],
                "bytes": f["size"],
                "uploaded": f["upload-time"],
            }
            for f in index["files"]
        ]
    )
    .with_columns(
        pl.col("uploaded").str.to_datetime(time_zone="UTC").dt.replace_time_zone(None),
        version=pl.col("filename").str.extract(r"^polars-(.+?)(?:\.tar\.gz|-)", 1),
        kind=pl.when(pl.col("filename").str.ends_with(".whl"))
        .then(pl.lit("wheel"))
        .otherwise(pl.lit("sdist")),
    )
    .filter(pl.col("uploaded") < CUTOFF)
)
print(
    f"   api-version {index['meta']['api-version']}; files before {CUTOFF:%Y-%m-%d}: {files.height:,}"
)
print(
    f"   versions: {files['version'].n_unique()}, first upload {files['uploaded'].min()!s}"
)
per_year = (
    files.group_by(year=pl.col("uploaded").dt.year())
    .agg(
        versions=pl.col("version").n_unique(),
        wheels=(pl.col("kind") == "wheel").sum(),
        gb=(pl.col("bytes").sum() / 1e9).round(2),
    )
    .sort("year")
)
with pl.Config(tbl_hide_dataframe_shape=True, tbl_hide_column_data_types=True):
    print(per_year)
assert all(re.fullmatch(r"\d+\.\d+\.\d+.*", v) for v in files["version"].unique())


# 2. A local API that pages its results and sometimes refuses: what a client has to handle
SOURCE = pl.read_parquet("data/rides.parquet", n_rows=1000).with_columns(
    pl.col("start").cast(pl.String)
)
REFUSE = {2: (429, {"Retry-After": "1"}), 4: (503, {}), 5: (429, {"Retry-After": "1"})}


class RidesAPI(BaseHTTPRequestHandler):
    calls = 0

    def do_GET(self) -> None:  # the method name http.server calls for a GET
        RidesAPI.calls += 1
        if RidesAPI.calls in REFUSE:
            code, headers = REFUSE[RidesAPI.calls]
            self.send_response(code)
            for k, v in headers.items():
                self.send_header(k, v)
            self.end_headers()
            return
        q = parse_qs(urlparse(self.path).query)
        cursor, limit = int(q.get("cursor", ["0"])[0]), int(q.get("limit", ["250"])[0])
        page = SOURCE.slice(cursor, limit)
        nxt = cursor + limit if cursor + limit < SOURCE.height else None
        body = json.dumps({"data": page.to_dicts(), "next_cursor": nxt}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args: object) -> None:  # keep the output quiet
        pass


def get_json(url: str, max_tries: int = 5) -> dict:
    """GET a URL, waiting and retrying on 429 (too many requests) and 5xx (server errors)."""
    for attempt in range(max_tries):
        try:
            with urllib.request.urlopen(url, timeout=10) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = float(e.headers.get("Retry-After", "1"))
            elif e.code >= 500:
                wait = 0.5 * 2**attempt  # exponential backoff: 0.5 s, 1 s, 2 s, ...
            else:
                raise  # 4xx other than 429: retrying will not help
            print(f"   {urlparse(url).query:<22} -> {e.code}, waiting {wait:g} s")
            time.sleep(wait)
    raise RuntimeError(f"gave up after {max_tries} tries: {url}")


server = ThreadingHTTPServer(("127.0.0.1", 0), RidesAPI)  # port 0: any free port
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}/rides"
print("2. paging through the local API:")
t0 = time.perf_counter()
rows: list[dict] = []
cursor: int | None = 0
while cursor is not None:
    query = f"cursor={cursor}&limit=250"
    page = get_json(f"{base}?{query}")
    print(f"   {query:<22} -> 200, {len(page['data'])} rows")
    rows.extend(page["data"])
    cursor = page["next_cursor"]
server.shutdown()
got = pl.DataFrame(rows, schema=SOURCE.schema)
print(
    f"   {RidesAPI.calls} requests for {len(rows)} rows in {time.perf_counter() - t0:.1f} s; identical to the source: {got.equals(SOURCE)}"
)
