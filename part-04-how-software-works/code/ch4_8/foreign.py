"""A program on the page of the museum asks the server of Rides. Who stops it, and when?"""

import tempfile
import time
from pathlib import Path

from browser import Browser, Visitor
from keys import make_keys, server_keys
from web import Answer, Request, Server

MUSEUM = "https://museum.test"
QUESTIONS = {
    "GET": "fetch(`${rides}/price`)",
    "POST with JSON": """fetch(`${rides}/price`, {method: 'POST', body: '{"km": 4}',
        headers: {'Content-Type': 'application/json'}})""",
}
seen: list[str] = []
allowed = False


def handler(request: Request) -> Answer:
    if request.path != "/price":
        return Answer(200, b"<!doctype html><title>Museum</title>")
    origin = request.headers.get("origin", "")
    rules = []
    if allowed and origin.startswith(MUSEUM):
        rules = [("Access-Control-Allow-Origin", origin), ("Vary", "Origin")]
        if request.method == "OPTIONS":
            rules.append(("Access-Control-Allow-Headers", "content-type"))
    status = 204 if request.method == "OPTIONS" else 200
    seen.append(f"{request.method} {status}")
    return Answer(status, b"" if status == 204 else b"7.05", rules)


with tempfile.TemporaryDirectory() as folder:
    names = ("rides.example", "museum.test")
    finger = make_keys(Path(folder), *names)
    server = Server(handler, keys=server_keys(Path(folder), "http/1.1")).start()
    port = server.address[1]
    flag = f"--ignore-certificate-errors-spki-list={finger}"
    with Browser(flag, names=dict.fromkeys(names, "127.0.0.1")) as browser:
        print("                              the server sees         the program gets")
        for allowed in (False, True):
            print("Rides allows it" if allowed else "Rides says nothing")
            for name, question in QUESTIONS.items():
                with Visitor(browser) as visitor:
                    visitor.open(f"{MUSEUM}:{port}/")
                    seen.clear()
                    program = f"""const rides = 'https://rides.example:{port}';
                        {question}.then((a) => a.text()).catch((e) => String(e))"""
                    result = visitor.run(program)
                    time.sleep(0.2)
                print(f"    {name:26}{', '.join(seen):24}{result}")
