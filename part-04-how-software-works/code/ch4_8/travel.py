"""Which cookies travel along, when a foreign page sends the browser to Rides?"""

import tempfile
import time
from pathlib import Path

import web
from browser import Browser, Visitor
from keys import make_keys, server_keys
from ticket import cookies
from web import Answer, Request

KINDS = ("Strict", "Lax", "None", "")
WAYS = {
    "a link": "document.querySelector('a').click()",
    "a form with GET": "document.forms[0].submit()",
    "a form with POST": "document.forms[1].submit()",
    "a picture": "new Image().src = `${rides}/arrive`",
    "fetch": "fetch(`${rides}/arrive`, {mode: 'no-cors', credentials: 'include'})",
}
arrived: list[dict[str, str]] = []


def handler(request: Request) -> Answer:
    html = [("Content-Type", "text/html; charset=utf-8")]
    match request.path:
        case "/cookies":
            rules = [f"; SameSite={kind}" if kind else "" for kind in KINDS]
            lines = [
                ("Set-Cookie", f"{kind or 'silent'}=1; Path=/; Secure{rule}")
                for kind, rule in zip(KINDS, rules, strict=True)
            ]
            return Answer(200, b"Four cookies", [*html, *lines])
        case "/arrive":
            arrived.append(cookies(request))
            return Answer(200, b"Welcome", html)
        case "/page":
            rides = f"https://rides.example:{server.address[1]}"
            page = f"""<!doctype html><title>Page</title><a href="{rides}/arrive">Rides</a>
                <form action="{rides}/arrive"></form>
                <form action="{rides}/arrive" method="post"></form>
                <script>const rides = "{rides}";</script>"""
            return Answer(200, page.encode(), html)
    return Answer(404)


def travels(browser: Browser, host: str, program: str, age: float = 0) -> list[bool]:
    """Collects four cookies at Rides, goes to a page, and does something there."""
    port = server.address[1]
    with Visitor(browser) as visitor:
        visitor.open(f"https://rides.example:{port}/cookies")
        time.sleep(age)
        visitor.open(f"https://{host}:{port}/page")
        arrived.clear()
        visitor.run(f"{program}; 0")
        time.sleep(0.4)
    return [(kind or "silent") in arrived[0] for kind in KINDS]


def show(name: str, marks: list[bool]) -> None:
    print(f"  {name:28}" + "".join(f"{'yes' if mark else '-':>8}" for mark in marks))


with tempfile.TemporaryDirectory() as folder:
    names = ("rides.example", "museum.test")
    finger = make_keys(Path(folder), *names)
    server = web.Server(handler, keys=server_keys(Path(folder), "http/1.1")).start()
    flag = f"--ignore-certificate-errors-spki-list={finger}"
    with Browser(flag, names=dict.fromkeys(names, "127.0.0.1")) as browser:
        print(
            f"{'SameSite=':30}" + "".join(f"{kind or 'nothing':>8}" for kind in KINDS)
        )
        for host in names:
            print(f"from a page of {host}")
            for name, program in WAYS.items():
                show(name, travels(browser, host, program))
        post = "a form with POST"
        show(f"{post}, 2 min later", travels(browser, host, WAYS[post], age=125))
