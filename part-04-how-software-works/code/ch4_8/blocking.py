"""When does the first picture appear, if one file on the page is slow?"""

import statistics
import time

from stage import Stage
from web import Answer, Request

SLOW = 2.0  # seconds that the server needs for one of the files
HEADS = {
    "a script": '<script src="/slow.js"></script>',
    "a script, defer": '<script src="/slow.js" defer></script>',
    "a script, async": '<script src="/slow.js" async></script>',
    "a stylesheet": '<link rel="stylesheet" href="/slow.css">',
    "a picture": "",
}


def handler(request: Request) -> Answer:
    if request.path.startswith("/slow"):
        time.sleep(SLOW)
        kind = "text/css" if request.path.endswith("css") else "text/javascript"
        return Answer(200, b"", [("Content-Type", kind)])
    head = list(HEADS.values())[int(request.query or 0)]
    body = "<h1>Rides</h1>" + ("" if head else '<img src="/slow.png">')
    kind = "text/html; charset=utf-8"
    page = f"<!doctype html><title>Rides</title>{head}{body}"
    return Answer(200, page.encode(), [("Content-Type", kind)])


with Stage() as stage:
    stage.wire.change(ms=60, mbit=10)
    address = stage.open_server(handler)
    print("the slow file      first picture")
    for number, name in enumerate(HEADS):
        loads = [stage.new_load(f"{address}/?{number}") for _ in range(5)]
        print(f"{name:18}{statistics.median(paint for _, paint in loads):8.0f} ms")
