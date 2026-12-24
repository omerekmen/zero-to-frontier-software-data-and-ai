"""The page of Rides: a page, a stylesheet, a program, a map of many pictures, and a list.

python rides_page.py opens it at http://localhost:8000."""

import hashlib
import json
import random
from pathlib import Path

import city
from web import Answer, Request, Server

FOLDER = Path(__file__).with_name("site")
KINDS = {
    ".css": "text/css",
    ".js": "text/javascript",
    ".png": "image/png",
    ".svg": "image/svg+xml",
}
FOR_EVER = ("Cache-Control", "public, max-age=31536000, immutable")  # one year
ASK_FIRST = ("Cache-Control", "no-cache")
NEVER = ("Cache-Control", "no-store")


def fingerprint(content: bytes) -> str:
    """Eight signs that change with the content (chapter 4.9)."""
    return hashlib.sha256(content).hexdigest()[:8]


def last_rides(number: int) -> bytes:
    dice = random.Random(4)
    places = ["Airport", "Station", "Museum", "Harbour", "Market", "Hospital", "Park"]
    rides = []
    for ride in range(number):
        start, end = dice.sample(places, 2)
        cents = 325 + 95 * dice.randint(1, 12)
        rides.append({"ride": 812 - ride, "from": start, "to": end, "cents": cents})
    return json.dumps({"rides": rides}).encode()


class Page:
    """Knows a few names, and nothing else. No path can lead it to a foreign file."""

    def __init__(self, columns: int = 4, rows: int = 3, more_style: str = "") -> None:
        self.files: dict[str, Answer] = {}
        page = (FOLDER / "index.html").read_text()
        for file in (FOLDER / name for name in ("icon.svg", "style.css", "app.js")):
            content = file.read_bytes()
            if file.suffix == ".css":
                content += more_style.encode()
            page = page.replace("{{" + file.name + "}}", self.add(file, content))
        pictures = ""
        for name, picture in city.tiles(columns, rows).items():
            path = self.add(Path(name), picture)
            pictures += f'<img src="/{path}" alt="" width="256" height="256">\n'
        self.page = page.replace("{{map}}", pictures).encode()
        self.tag = f'"{fingerprint(self.page)}"'

    def add(self, file: Path, content: bytes) -> str:
        """Gives every version of a file a name of its own, such as style.1f3a9c2e.css."""
        folder = "map/" if file.suffix == ".png" else ""
        name = f"{folder}{file.stem}.{fingerprint(content)}{file.suffix}"
        kind = ("Content-Type", KINDS[file.suffix])
        self.files[f"/{name}"] = Answer(200, content, [kind, FOR_EVER])
        return name

    def __call__(self, request: Request) -> Answer:
        if request.method not in ("GET", "HEAD"):
            return Answer(405, headers=[("Allow", "GET, HEAD")])
        if request.path == "/":
            rules = [ASK_FIRST, ("ETag", self.tag)]
            if request.headers.get("if-none-match") == self.tag:
                return Answer(304, headers=rules)
            kind = ("Content-Type", "text/html; charset=utf-8")
            return Answer(200, self.page, [kind, *rules])
        if request.path == "/rides.json":
            kind = ("Content-Type", "application/json")
            return Answer(200, last_rides(6), [kind, NEVER])
        missing = Answer(404, b"There is nothing here\n")
        return self.files.get(request.path, missing)


if __name__ == "__main__":
    server = Server(Page(), ("127.0.0.1", 8000))
    print("Rides is open at http://localhost:8000")
    server.serve()
