"""A server that remembers its visitors. HTTP forgets everything, so a ticket has to help."""

import secrets
from urllib.parse import parse_qs

from client import Client, Reply
from web import Answer, Request, Server

NAME = "__Host-ticket"
RULES = "Path=/; Secure; HttpOnly; SameSite=Lax"
MONTH = 30 * 24 * 3600


def cookies(request: Request) -> dict[str, str]:
    pairs = request.headers.get("cookie", "").split("; ")
    return dict(pair.split("=", 1) for pair in pairs if "=" in pair)


class Desk:
    def __init__(self) -> None:
        self.guests: dict[str, str] = {}  # which ticket belongs to whom

    def __call__(self, request: Request) -> Answer:
        ticket = cookies(request).get(NAME, "")
        match request.method, request.path:
            case "GET", "/":
                guest = self.guests.get(ticket, "stranger")
                return Answer(200, f"Hello, {guest}!".encode())
            case "POST", "/hello":
                name = parse_qs(request.body.decode()).get("name", ["nobody"])[0]
                ticket = secrets.token_urlsafe(24)  # nobody can guess it
                self.guests[ticket] = name
                return self.back_to_start(f"{ticket}; Max-Age={MONTH}")
            case "POST", "/goodbye":
                self.guests.pop(ticket, None)  # from now on, this ticket is only paper
                return self.back_to_start("; Max-Age=0")
        return Answer(404)

    def back_to_start(self, cookie: str) -> Answer:
        cookie = f"{NAME}={cookie}; {RULES}"
        return Answer(303, headers=[("Location", "/"), ("Set-Cookie", cookie)])


def show(visitor: Client, method: str, path: str, ticket: str, body: str = "") -> Reply:
    """One question and its answer, as a browser would send them."""
    headers = {"Cookie": f"{NAME}={ticket}"} if ticket else {}
    reply = visitor.ask(method, path, headers, body.encode())
    print(f"> {method} {path}  {body}".rstrip())
    print(f">     cookie: {ticket[:6]}..." if ticket else ">     no cookie")
    print(f"< {reply.status} {reply.body.decode()}".rstrip())
    for name in ("location", "set-cookie"):
        if name in reply.headers:
            print(f"<     {name}: {reply.headers[name]}")
    return reply


if __name__ == "__main__":
    server = Server(Desk()).start()
    with Client(server.address) as ana:
        show(ana, "GET", "/", "")
        reply = show(ana, "POST", "/hello", "", "name=Ana")
        ticket = reply.headers["set-cookie"].partition(";")[0].partition("=")[2]
        show(ana, "GET", "/", ticket)
        show(ana, "GET", "/", "")
        show(ana, "POST", "/goodbye", ticket)
        show(ana, "GET", "/", ticket)
