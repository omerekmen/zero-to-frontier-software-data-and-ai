"""Orders are accepted only from our own pages. The browser itself says where they begin."""

import tempfile
from pathlib import Path

from browser import Browser, Visitor
from keys import make_keys, server_keys
from web import Answer, Handler, Request, Server


def only_from_home(handler: Handler) -> Handler:
    """Refuses orders that a foreign page sends in the name of a visitor."""

    def answer(request: Request) -> Answer:
        safe = request.method in ("GET", "HEAD", "OPTIONS")
        # Programs such as curl do not send this header. They also have no foreign tickets.
        site = request.headers.get("sec-fetch-site", "none")
        if not safe and site not in ("same-origin", "none"):
            return Answer(403, b"This order comes from a foreign page")
        return handler(request)

    return answer


def rides(request: Request) -> Answer:
    if request.method == "POST":
        return Answer(201, b"Ben is on his way")
    port = request.headers["host"].partition(":")[2]
    form = f'<form action="https://rides.example:{port}/rides" method="post"></form>'
    kind = ("Content-Type", "text/html")
    return Answer(200, f"<!doctype html><title>Page</title>{form}".encode(), [kind])


if __name__ == "__main__":
    names = dict.fromkeys(("rides.example", "museum.test"), "127.0.0.1")
    with tempfile.TemporaryDirectory() as folder:
        finger = make_keys(Path(folder), *names)
        keys = server_keys(Path(folder), "http/1.1")
        port = Server(only_from_home(rides), keys=keys).start().address[1]
        trust = f"--ignore-certificate-errors-spki-list={finger}"
        with Browser(trust, names=names) as browser:
            for host in names:
                with Visitor(browser) as visitor:
                    visitor.open(f"https://{host}:{port}/")
                    visitor.run("document.forms[0].submit()")
                    browser.wait_for("Page.loadEventFired", visitor.session)
                    result = visitor.run("document.body.innerText")
                print(f"a form on {host}: {result}")
