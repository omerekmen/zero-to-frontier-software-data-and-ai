"""One memory for many visitors: what happens when a page says nothing about this?"""

from client import Client
from memory import Memory
from web import Answer, Request, Server


def account(rule: str) -> Server:
    def handler(request: Request) -> Answer:
        name = request.headers.get("cookie", "ticket=nobody").partition("=")[2]
        text = f"Hello {name}, you have 812 points."
        return Answer(200, text.encode(), [("Cache-Control", rule)])

    return Server(handler).start()


def show(rule: str) -> None:
    client = Client(account(rule).address)
    shared = Memory(lambda path, more: client.ask("GET", path, more), lambda: 0.0, True)
    print(f"Cache-Control: {rule}")
    for name in ("Ana", "Ben"):
        reply = shared.get("/account", {"Cookie": f"ticket={name}"})
        print(f"    {name} sees: {reply.body.decode()}")


show("max-age=60")
show("private, max-age=60")
