"""One app under two servers that know nothing of each other. The contract is called WSGI."""

import io
import sys
import threading
from collections.abc import Callable
from http.client import HTTPConnection
from urllib.parse import parse_qs
from wsgiref.simple_server import WSGIRequestHandler, make_server
from wsgiref.types import StartResponse, WSGIApplication, WSGIEnvironment

from web import Answer, Handler, Request, Server

FARES = {"Lisbon": (325, 95), "Madrid": (350, 110), "Porto": (300, 90)}  # in cents


def app(environ: WSGIEnvironment, start_response: StartResponse) -> list[bytes]:
    """The application. It has never heard of sockets, threads and bytes on the way."""
    query = parse_qs(environ["QUERY_STRING"])
    start, per_km = FARES[query["city"][0]]
    cents = round(start + per_km * float(query["km"][0]))
    start_response("200 OK", [("Content-Type", "text/plain")])
    return [f"{cents / 100:.2f}, says {environ['SERVER_SOFTWARE']}\n".encode()]


def under_contract(app: WSGIApplication) -> Handler:
    """Lets our server of chapter 4.8 run every app that keeps the contract."""

    def handler(request: Request) -> Answer:
        name, _, port = request.headers["host"].partition(":")
        environ: WSGIEnvironment = {
            "REQUEST_METHOD": request.method,
            "SCRIPT_NAME": "",
            "PATH_INFO": request.path,
            "QUERY_STRING": request.query,
            "CONTENT_TYPE": request.headers.get("content-type", ""),
            "CONTENT_LENGTH": str(len(request.body)),
            "SERVER_NAME": name,
            "SERVER_PORT": port or "80",
            "SERVER_PROTOCOL": "HTTP/1.1",
            "SERVER_SOFTWARE": "our web.py",
            "wsgi.version": (1, 0),
            "wsgi.url_scheme": "http",
            "wsgi.input": io.BytesIO(request.body),
            "wsgi.errors": sys.stderr,
            "wsgi.multithread": True,
            "wsgi.multiprocess": False,
            "wsgi.run_once": False,
        }
        for name, value in request.headers.items():
            environ["HTTP_" + name.upper().replace("-", "_")] = value
        answer = Answer(500)

        def start_response(
            status: str, headers: list[tuple[str, str]], problem: object = None, /
        ) -> Callable[[bytes], object]:
            answer.status, answer.headers = int(status.split()[0]), headers
            return early.append  # very old apps write their body in this way

        early: list[bytes] = []
        pieces = app(environ, start_response)
        answer.body = b"".join([*early, *pieces])
        return answer

    return handler


class Quiet(WSGIRequestHandler):
    def log_message(self, *_: object) -> None:
        pass


if __name__ == "__main__":
    theirs = make_server("127.0.0.1", 0, app, handler_class=Quiet)
    threading.Thread(target=theirs.serve_forever, daemon=True).start()
    ours = Server(under_contract(app)).start()
    for name, port in (("theirs", theirs.server_port), ("ours", ours.address[1])):
        visitor = HTTPConnection("127.0.0.1", port)
        visitor.request("GET", "/price?city=Lisbon&km=6.4")
        print(f"{name:8}{visitor.getresponse().read().decode()}", end="")
