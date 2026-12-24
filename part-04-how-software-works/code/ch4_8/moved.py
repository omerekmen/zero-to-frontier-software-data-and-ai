"""An order goes to an old address. What arrives at the new one?"""

from browser import Browser, Visitor
from web import Answer, Request, Server

arrived: list[str] = []


def handler(request: Request) -> Answer:
    if request.path.startswith("/old/"):
        status = int(request.path.removeprefix("/old/"))
        return Answer(status, headers=[("Location", "/new")])
    if request.path == "/new":
        body = f"with {len(request.body)} bytes" if request.body else "without a body"
        arrived.append(f"{request.method} {body}")
    return Answer(200, b"<!doctype html><title>Rides</title>")


server = Server(handler).start()
with Browser() as browser, Visitor(browser) as visitor:
    visitor.open(f"http://localhost:{server.address[1]}")
    print("status   a GET becomes          a POST with 9 bytes becomes")
    for status in (301, 302, 303, 307, 308):
        arrived.clear()
        for wish in ("", ", {method: 'POST', body: '{\"km\": 4}'}"):
            visitor.run(f"fetch('/old/{status}'{wish}).then((answer) => answer.text())")
        print(f"{status}      {arrived[0]:23}{arrived[1]}")
