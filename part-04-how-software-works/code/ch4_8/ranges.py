"""Exercise 7: a server that can also send a part of a file."""

import re

from client import Client
from rides_page import Page
from web import Answer, Handler, Request, Server


def with_ranges(handler: Handler) -> Handler:
    """Gives a handler the ability to answer `Range: bytes=1000-1999`."""

    def answer(request: Request) -> Answer:
        whole = handler(request)
        wish = re.fullmatch(r"bytes=(\d+)-(\d*)", request.headers.get("range", ""))
        if not wish or whole.status != 200 or not isinstance(whole.body, bytes):
            return whole
        size = len(whole.body)
        first, last = int(wish[1]), min(int(wish[2] or size), size - 1)
        if first > last:
            return Answer(416, headers=[("Content-Range", f"bytes */{size}")])
        part = whole.body[first : last + 1]
        note = ("Content-Range", f"bytes {first}-{last}/{size}")
        return Answer(206, part, [*whole.headers, note])

    return answer


if __name__ == "__main__":
    page = Page()
    path = next(path for path in page.files if path.endswith(".png"))
    with Client(Server(with_ranges(page)).start().address) as visitor:
        whole = visitor.ask("GET", path).body
        parts = b""
        for wish in ("bytes=0-1999", "bytes=2000-3999", "bytes=4000-", "bytes=9999-"):
            reply = visitor.ask("GET", path, {"Range": wish})
            print(f"{wish:16}{reply.status}  {reply.headers['content-range']}")
            parts += reply.body
        print("The parts together are the whole picture:", parts == whole)
