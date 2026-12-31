"""Fetches one million real questions to a cache of Twitter. We only need to know which page each of them wants.

    python3.15 trace.py FOLDER               FOLDER gets the stream for `room.rs`

Twitter has given its questions away in 2020, without the names (https://github.com/twitter/cache-trace,
CC BY 4.0). This part of them lies in the simulator libCacheSim. We only take it if it is exactly the file
that we have seen before.
"""

import sys
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

PLACE = "https://raw.githubusercontent.com/1a1a11a/libCacheSim/develop/data/twitter_cluster52.csv"
SIZE = 37_690_270
HASH = "cf4d37d041569bb30c3bc32b7b54dd40b40438c53ee72e4919acf810063d189a"


def fetch() -> bytes:
    """The file from the net, but not one byte more than it should have."""
    with urlopen(PLACE, timeout=60) as answer:
        file: bytes = answer.read(SIZE + 1)
    if sha256(file).hexdigest() != HASH:
        raise SystemExit("this is another file than the one that we know")
    return file


if __name__ == "__main__":
    stream = Path(sys.argv[1]) / "twitter.txt"
    if not stream.exists():
        rows = fetch().decode("ascii").splitlines()
        pages = [row.split(",")[1].strip() for row in rows if not row.startswith("#")]
        stream.parent.mkdir(parents=True, exist_ok=True)
        stream.write_text("".join(f"{page}\n" for page in pages))
