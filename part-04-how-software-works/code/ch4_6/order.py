"""Orders a ride with TCP. Usage: order.py serve, and then order.py ADDRESS"""

import socket
import sys
from contextlib import suppress


def serve() -> None:
    with socket.create_server(("", 8000)) as door:
        while True:
            connection, _ = door.accept()
            with connection, suppress(ValueError):  # some visitors talk nonsense
                city, km = connection.recv(1000).decode().split()
                price = 325 + 95 * float(km)
                connection.sendall(f"{city}: {price:.0f} cents\n".encode())


def order(address: str) -> None:
    with socket.create_connection((address, 8000), timeout=3) as connection:
        connection.sendall(b"Lisbon 4.2\n")
        print(connection.recv(1000).decode(), end="")


if __name__ == "__main__":
    serve() if sys.argv[1] == "serve" else order(sys.argv[1])
