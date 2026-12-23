"""Eight visitors open the page of Rides (chapter 4.1). Does its server count them all?"""

import sys
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread

sys.path.insert(0, str(Path(__file__).parent.parent / "ch4_1"))
import rides

VISITORS, TIMES = 8, 5_000


class Door(rides.Door):
    def log_message(self, format: str, *values: object) -> None:
        """No line on the screen for every request."""


def visit(port: int) -> None:
    connection = HTTPConnection("localhost", port)
    for _ in range(TIMES):
        connection.request("GET", "/")
        connection.getresponse().read()


if __name__ == "__main__":
    server = ThreadingHTTPServer(("localhost", 0), Door)
    Thread(target=server.serve_forever, daemon=True).start()
    visitors = [
        Thread(target=visit, args=(server.server_port,)) for _ in range(VISITORS)
    ]
    for visitor in visitors:
        visitor.start()
    for visitor in visitors:
        visitor.join()
    kind = "standard" if sys._is_gil_enabled() else "free-threaded"
    print(f"{kind}: {VISITORS * TIMES} answers, {rides.Door.answered} counted")
