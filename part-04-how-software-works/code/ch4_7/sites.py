"""Three pages of three customers, on one computer with one address."""

import http.client
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from messages import Kind
from resolver import Resolver
from world import World

PAGES = {
    "blog.rides.example": "News from Rides: we now drive to the airport.",
    "museum.test": "The museum is open from 10 to 18 o'clock.",
    "houses.test": "We have a house for every page.",
}


class House(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        # Whom do you want to see?
        name = self.headers.get("Host", "").partition(":")[0].lower()
        page = PAGES.get(name)
        self.send_response(HTTPStatus.OK if page else HTTPStatus.NOT_FOUND)
        self.end_headers()
        self.wfile.write((page or f"Nobody with the name {name} lives here.").encode())

    def log_message(self, *_: object) -> None:
        pass


def visit(address: str, name: str) -> str:
    line = http.client.HTTPConnection(address, 8000, timeout=2)
    line.request("GET", "/", headers={"Host": name})
    reply = line.getresponse()
    return f"{reply.status} {reply.read().decode()}"


if __name__ == "__main__":
    house = ThreadingHTTPServer(("127.0.0.7", 8000), House)
    threading.Thread(target=house.serve_forever, daemon=True).start()
    with World():
        resolver = Resolver()
        for name in PAGES:
            address = resolver.find(name + ".", Kind.A)[1][-1].value
            print(f"{name:20}{address}  {visit(address, name)}")
        print(f"{'(only the address)':20}{address}  {visit(address, address)}")
    house.shutdown()
