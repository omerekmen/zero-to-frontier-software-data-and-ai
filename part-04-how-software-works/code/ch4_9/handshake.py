"""Our own TLS asks a server that uses OpenSSL. Who says what, and what can others read?"""

import socket
import ssl
import tempfile
import threading
from pathlib import Path

import tls
from offices import Papers


def serve(door: socket.socket, keys: ssl.SSLContext) -> None:
    connection, _ = door.accept()
    with keys.wrap_socket(connection, server_side=True) as talk:
        talk.recv(4096)
        talk.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 4\r\n\r\n7.05")
        talk.unwrap()


def show(arrow: str, what: tls.Say, size: int, closed: bool) -> None:
    name = what.name.title().replace("_", "")
    print(f"{arrow} {name:22}{size:5} bytes   {'closed' if closed else 'open'}")


with tempfile.TemporaryDirectory() as place:
    papers = Papers.new("rides.example")
    keys, _ = papers.for_openssl(Path(place))
    door = socket.create_server(("127.0.0.1", 0))
    server = threading.Thread(target=serve, args=(door, keys))
    server.start()
    with (
        socket.create_connection(door.getsockname()) as wire,
        tls.connect(wire, "rides.example", [papers.root], watch=show) as talk,
    ):
        question = b"GET /price HTTP/1.1\r\nHost: rides.example\r\n\r\n"
        talk.sendall(question)
        print(
            f"> {question.splitlines()[0].decode():22}{len(question):5} bytes   closed"
        )
        answer = talk.recv(4096)
        print(f"< {answer.splitlines()[0].decode():22}{len(answer):5} bytes   closed")
        assert talk.recv(1) == b""  # the goodbye
        talk.shutdown(socket.SHUT_WR)
    server.join()
