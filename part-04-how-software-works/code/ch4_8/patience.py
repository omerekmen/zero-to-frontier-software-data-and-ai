"""A visitor who sends one letter every half second. How long does a server listen?"""

import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import web

QUESTION = b"GET / HTTP/1.1\r\nHost: rides.example\r\n" + b"a: b\r\n" * 100


class Kind(BaseHTTPRequestHandler):
    timeout = 2  # seconds of silence, and every letter breaks the silence

    def log_message(self, *_: object) -> None:
        """Writes nothing."""


class Quiet(HTTPServer):
    def handle_error(self, *_: object) -> None:
        """Our visitor leaves in the middle of a sentence, and we know it."""


def listens(address: tuple[str, int]) -> str:
    begin = time.monotonic()
    with socket.create_connection(address) as visitor:
        visitor.settimeout(0.5)
        for letter in QUESTION:
            if time.monotonic() - begin > 10:
                return "still listens after 10 s"
            try:
                visitor.sendall(bytes([letter]))
                if not visitor.recv(100):
                    break
            except TimeoutError:
                continue  # no answer yet, so here comes the next letter
            except OSError:
                break
    return f"hangs up after {time.monotonic() - begin:.0f} s"


web.PATIENCE = 2
kind = Quiet(("127.0.0.1", 0), Kind)
threading.Thread(target=kind.serve_forever, daemon=True).start()
ours = web.Server(lambda request: web.Answer(200)).start()
print("http.server, 2 s for every read:     ", listens(("127.0.0.1", kind.server_port)))
print("web.py, 2 s for the whole question:  ", listens(ours.address))
