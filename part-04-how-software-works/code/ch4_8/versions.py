"""One page, two real servers, and three versions of HTTP on a good and on a bad line.

Usage: python versions.py NGINX CADDY, two folders with the unpacked images of both."""

import csv
import statistics
import subprocess
import sys
import time
from contextlib import ExitStack
from pathlib import Path

from browser import Visitor
from rides_page import Page
from stage import Loaded, Stage

VISITS = {"good": 5, "bad": 20}
IDLE = 3  # after so many seconds, the servers close a connection that nobody uses
PORTS = {"HTTP/1.1": 8001, "HTTP/2": 8002, "HTTP/3": 8003}
SHORT = {"HTTP/1.1": "http/1.1", "HTTP/2": "h2", "HTTP/3": "h3"}  # as Chrome calls them
NGINX = """
daemon off;
worker_processes 1;
error_log /dev/null;
events {}
http {
    include /etc/nginx/mime.types;
    access_log off;
    root /tmp/rides;
    ssl_certificate /tmp/rides/certificate.pem;
    ssl_certificate_key /tmp/rides/key.pem;
    keepalive_timeout 3s;
    server { listen 8001 ssl; }
    server { listen 8002 ssl; http2 on; }
    server {
        listen 8003 ssl;
        listen 8003 quic reuseport;
        http2 on;
        add_header Alt-Svc 'h3=":8003"; ma=86400';
    }
}
"""
CADDY_OPTIONS = """
    servers :PORT {
        protocols LANGUAGES
        timeouts {
            idle 3s
        }
    }
"""
CADDY_SITE = """
https://rides.example:PORT {
    tls /tmp/rides/certificate.pem /tmp/rides/key.pem
    root * /tmp/rides
    file_server
}
"""


def caddy_settings() -> str:
    options, sites = "admin off\nauto_https off\n", ""
    for port, languages in ((8001, "h1"), (8002, "h1 h2"), (8003, "h1 h2 h3")):
        options += CADDY_OPTIONS.replace("PORT", str(port)).replace(
            "LANGUAGES", languages
        )
        sites += CADDY_SITE.replace("PORT", str(port))
    return f"{{\n{options}}}\n{sites}"


SERVERS = {
    "nginx": (NGINX, "nginx -c /tmp/rides/settings"),
    "Caddy": (
        caddy_settings(),
        "caddy run --adapter caddyfile --config /tmp/rides/settings",
    ),
}


def write_site(folder: Path) -> None:
    """The same page as ours, but with 48 pictures, as on a large screen."""
    page = Page(8, 6)
    folder.joinpath("map").mkdir(parents=True, exist_ok=True)
    folder.joinpath("index.html").write_bytes(page.page)
    folder.joinpath("rides.json").write_text('{"rides": []}')
    folder.joinpath("hello.txt").write_text("Hello!")
    for path, answer in page.files.items():
        if isinstance(answer.body, bytes):
            folder.joinpath(path[1:]).write_bytes(answer.body)


def visit(stage: Stage, address: str, number: int, loss: float) -> list[list[Loaded]]:
    """Several people open the page, one after the other.

    They have been on this server before, so their browsers know what it can do. But the
    page is new to them, and all old connections are closed."""
    with ExitStack() as stack:
        visitors = [stack.enter_context(Visitor(stage.browser)) for _ in range(number)]
        stage.wire.change(ms=60, mbit=20)
        for _ in range(2):  # first the browser hears about HTTP/3, and then it tries it
            for visitor in visitors:
                visitor.open(f"{address}/hello.txt")
            time.sleep(IDLE + 0.3)
        stage.wire.change(ms=60, mbit=20, loss=loss)
        return [stage.load(visitor, f"{address}/")[0] for visitor in visitors]


def measure(stage: Stage, name: str, root: Path) -> list[tuple[str, str, str, int]]:
    folder = root / "tmp/rides"
    write_site(folder)
    for file in ("key.pem", "certificate.pem"):
        folder.joinpath(file).write_bytes(stage.place.joinpath(file).read_bytes())
    settings, command = SERVERS[name]
    folder.joinpath("settings").write_text(settings)
    words = ["chroot", str(root), *command.split()]
    nothing = subprocess.DEVNULL
    server = stage.wire.server.do(subprocess.Popen, words, stderr=nothing)
    time.sleep(1)
    rows = []
    for line, loss in (("good", 0), ("bad", 0.02)):
        for version, port in PORTS.items():
            address = f"https://rides.example:{port}"
            pages = visit(stage, address, VISITS[line], loss)
            used = [
                file.language == SHORT[version] for files in pages for file in files
            ]
            times = [max(file.ends for file in files) for files in pages]
            slow = statistics.quantiles(times, n=10, method="inclusive")[-1]
            print(
                f"{name:8}{line:7}{version:9}{statistics.mean(used):6.1%}"
                f"{statistics.median(times):15.0f} ms{slow:19.0f} ms"
                f"{sum(time > 2000 for time in times):13} of {len(times)}",
                flush=True,
            )
            rows += [(name, line, version, round(time)) for time in times]
    server.terminate()
    server.wait()
    return rows


def main(*roots: str) -> None:
    print(
        "60 ms there and back, 20 Mbit/s, 53 files; the bad line loses 2 of 100 packets"
    )
    print(
        "server  line   version   used   the middle visit   the slow one of ten"
        "   longer than 2 s"
    )
    # Our certificate is home-made, and Chrome accepts it for HTTP/3 only with this flag. We
    # name a port that does not exist, because nobody should force Chrome to use HTTP/3.
    with Stage("--origin-to-force-quic-on=rides.example:1") as stage:
        rows = []
        for name, root in zip(SERVERS, roots, strict=True):
            rows += measure(stage, name, Path(root))
    with Path("versions.csv").open("w", newline="") as file:
        heads = ("server", "line", "version", "milliseconds")
        csv.writer(file).writerows([heads, *rows])


if __name__ == "__main__":
    main(*sys.argv[1:])
