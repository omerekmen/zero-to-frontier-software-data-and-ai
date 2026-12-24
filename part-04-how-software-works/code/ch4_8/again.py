"""The memory of a real browser: what does it still ask for when you come back?"""

import time

from browser import Visitor
from rides_page import Page
from stage import Stage
from web import Answer, Request

old, new = Page(), Page(more_style="h1 { color: green }")
page = old
asked: list[tuple[str, int]] = []


def handler(request: Request) -> Answer:
    answer = page(request)
    asked.append((request.path, answer.status))
    return answer


with Stage() as stage, Visitor(stage.browser) as visitor:
    stage.wire.change(ms=60, mbit=10)
    address = stage.open_server(handler)
    for name, now in (("first visit", old), ("again", old), ("a new stylesheet", new)):
        page = now
        asked.clear()
        packets = stage.wire.packets
        files, _ = stage.load(visitor, address)
        everything = max(file.ends for file in files)
        packets = stage.wire.packets - packets
        print(f"{name}: {len(asked)} questions, {packets} packets, {everything:.0f} ms")
        if len(asked) < 5:
            print("".join(f"    {status} {path}\n" for path, status in asked), end="")
        visitor.open("about:blank")
        time.sleep(0.5)
