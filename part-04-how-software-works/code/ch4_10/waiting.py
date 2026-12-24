"""Ana, Ben and somebody without manners visit the first servers.

Usage: python waiting.py FOLDER, with the programs that the compiler has written."""

import contextlib
import socket
import struct
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from pathlib import Path

ADDRESS = ("127.0.0.1", 8000)
SILENCE = 2.0  # seconds


@contextlib.contextmanager
def running(*words: str | Path) -> Iterator[subprocess.Popen[str]]:
    server = subprocess.Popen(words, stderr=subprocess.PIPE, text=True)
    time.sleep(0.3)
    try:
        yield server
    finally:
        server.terminate()
        server.wait()


def ask(line: socket.socket, question: str) -> str:
    line.sendall(f"{question}\n".encode())
    return line.recv(100).decode().strip()


def be_silent() -> None:
    """Opens a connection, says nothing, and leaves after two seconds."""
    with socket.create_connection(ADDRESS):
        time.sleep(SILENCE)


def wait_for_an_answer(silent: int) -> float:
    crowd = [threading.Thread(target=be_silent) for _ in range(silent)]
    for visitor in crowd:
        visitor.start()
    time.sleep(0.1)
    begin = time.perf_counter()
    with socket.create_connection(ADDRESS) as ben:
        ask(ben, "Porto 2")
    waited = time.perf_counter() - begin
    for visitor in crowd:
        visitor.join()
    return waited


if __name__ == "__main__":
    programs = Path(sys.argv[1])
    with running(programs / "first") as server:
        with socket.create_connection(ADDRESS) as ana:
            for question in ("Lisbon 6.4", "Paris 6.4"):
                print(f"{question:12}->  {ask(ana, question)}")
        rude = socket.create_connection(ADDRESS)
        rude.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        rude.close()  # without a goodbye
        _, message = server.communicate(timeout=1)
        print("the first server has ended:", message.strip())
    for kind, silent in (("one", 1), ("threads", 4), ("pool", 3), ("pool", 4)):
        with running(programs / "second", kind):
            waited = wait_for_an_answer(silent)
        print(f"{kind:8} {silent} silent, and Ben waits {waited:4.1f} s")
