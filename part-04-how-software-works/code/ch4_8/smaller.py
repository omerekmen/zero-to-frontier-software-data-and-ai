"""How much smaller do files become, and how long does it take?"""

import gzip
import time
from collections.abc import Callable

from compression import zstd

import city
from rides_page import Page, last_rides

page = Page(8, 6)
FILES = {
    "the page": page.page,
    "500 rides, JSON": last_rides(500),
    "a picture, PNG": next(iter(city.tiles(1, 1).values())),
}


def squeeze(name: str, content: bytes, work: Callable[[bytes], bytes]) -> str:
    result = b""
    best = 1e9
    for _ in range(200):
        begin = time.perf_counter()
        result = work(content)
        best = min(best, time.perf_counter() - begin)
    return f"{len(result):10,} bytes in {1e6 * best:5,.0f} µs"


print("                       as it is              gzip                      zstd")
for name, content in FILES.items():
    print(f"{name:18}{len(content):7,} bytes", end="")
    print(squeeze(name, content, lambda data: gzip.compress(data, 6)), end="")
    print(squeeze(name, content, lambda data: zstd.compress(data, 3)))
