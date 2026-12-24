"""Six letters that can be read in two ways. Which server refuses them?

Usage, as administrator: python strict.py FOLDER NGINX CADDY, with the programs that the
compiler has written, and with two folders with the unpacked images."""

import socket
import subprocess
import sys
import time
from pathlib import Path

from fronts import SETTINGS, caddy, nginx, running

BOTH = "Content-Length: 5\r\nTransfer-Encoding: chunked\r\n"
LETTERS = {  # every body is empty or harmless, however you read it
    "a length and chunks": f"{BOTH}\r\n0\r\n\r\n",
    "two lengths": "Content-Length: 5\r\nContent-Length: 7\r\n\r\n12345",
    "Content-Length: +5": "Content-Length: +5\r\n\r\n12345",
    "a space before the colon": "Content-Length : 5\r\n\r\n12345",
    "a line that ends with \\n": "X-Name: Ana\nContent-Length: 0\r\n\r\n",
    "two hosts": "Host: museum.test\r\nContent-Length: 0\r\n\r\n",
}


def status(port: int, lines: str) -> str:
    """What does this server say? A refusal is a number from 400 to 499."""
    letter = (
        f"POST /rides HTTP/1.1\r\nHost: rides.example\r\nConnection: close\r\n{lines}"
    )
    with socket.create_connection(("127.0.0.1", port), timeout=3) as line:
        line.sendall(letter.encode())
        answer = line.makefile("rb").readline().split()
    number = int(answer[1])
    return f"{number}" if 400 <= number < 500 else f"{number} (!)"


def ask_all(port: int) -> list[str]:
    return [status(port, lines) for lines in LETTERS.values()]


def main(programs: Path, *roots: Path) -> None:
    answers = {}
    server = subprocess.Popen([programs / "rides", "loop", "127.0.0.1:8000"])
    time.sleep(0.3)
    answers["ours, in Rust"] = ask_all(8000)
    server.terminate()
    server.wait()
    for name, prepare, file, root in (
        ("nginx", nginx, "rides.conf", roots[0]),
        ("Caddy", caddy, "Caddyfile", roots[1]),
    ):
        with running(root, prepare(root, (SETTINGS / file).read_text())):
            answers[name] = ask_all(8080)
    print(" " * 26, *(f"{name:>15}" for name in answers))
    for row, letter in enumerate(LETTERS):
        print(f"{letter:26}", *(f"{column[row]:>15}" for column in answers.values()))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
