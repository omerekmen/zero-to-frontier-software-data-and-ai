"""The server hangs up without a word. What does the browser do with its question?"""

import time

from browser import Browser, Visitor
from web import Answer, Request, Server

arrived: list[int] = []


def handler(request: Request) -> Answer:
    if request.path == "/ride":
        arrived.append(request.connection)
        raise EOFError("we have ordered the car, but nobody hears about it")
    return Answer(
        200, b"<!doctype html><title>Rides</title>", [("Cache-Control", "no-store")]
    )


server = Server(handler).start()
address = f"http://localhost:{server.address[1]}"
with Browser() as browser:
    for method in ("GET", "POST"):
        with Visitor(browser) as visitor:
            visitor.open(address)
            arrived.clear()
            question = f"fetch('/ride', {{method: '{method}'}})"
            result = visitor.run(
                f"{question}.then((a) => a.status).catch((e) => String(e))"
            )
            time.sleep(0.3)
        print(
            f"{method}: asked once, arrived {len(arrived)} times, connections {arrived}"
        )
        print(f"    the program gets: {result}")
