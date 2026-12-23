"""Where are the drivers? With UDP. Usage: positions.py listen, and then positions.py ADDRESS"""

import socket
import sys


def listen() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as letterbox:
        letterbox.bind(("", 9000))
        while True:
            message, (address, port) = letterbox.recvfrom(1500)
            print(f"{address}:{port} says: {message.decode()}", flush=True)


def tell(address: str) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as post:
        post.sendto(b"Ana is at 38.7139 -9.1394", (address, 9000))


if __name__ == "__main__":
    listen() if sys.argv[1] == "listen" else tell(sys.argv[1])
