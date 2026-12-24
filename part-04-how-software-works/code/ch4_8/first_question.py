"""What does a real browser say when it opens a page?"""

import queue
import socket
import threading

from browser import Browser, Visitor

questions: queue.Queue[bytes] = queue.Queue()


def listen(connection: socket.socket) -> None:
    question = b""
    while piece := connection.recv(65_536):
        question += piece
        if question.endswith(b"\r\n\r\n"):
            questions.put(question)
            connection.sendall(b"HTTP/1.1 204 No Content\r\n\r\n")
            question = b""


def serve(door: socket.socket) -> None:
    while True:
        connection, _ = door.accept()  # a browser opens more than one, just in case
        threading.Thread(target=listen, args=(connection,), daemon=True).start()


door = socket.create_server(("127.0.0.1", 8000))
threading.Thread(target=serve, args=(door,), daemon=True).start()
with Browser() as browser, Visitor(browser) as visitor:
    visitor.call("Page.navigate", url="http://localhost:8000/")
    print(questions.get(timeout=10).decode().replace("\r\n", "\n").strip())
