"""A packet from the Wi-Fi of our small internet, byte by byte."""

import socket
from collections.abc import Callable

from internet import checksum

PACKET = bytes.fromhex(
    "45 00 00 35 b5 9c 40 00 40 11 99 21 c0 a8 01 14 c6 33 64 0a"  # IP
    "e2 4c 23 28 00 21 df 52"  # UDP
    "41 6e 61 20 69 73 20 61 74 20 33 38 2e 37 31 33 39 20 2d 39 2e 31 33 39 34"
)

number = int.from_bytes  # the byte with the highest value comes first
FIELDS: list[tuple[int, int, Callable[[bytes], object]]] = [
    (0, 1, lambda b: f"version {b[0] >> 4}, the header has {b[0] & 15} times 4 bytes"),
    (2, 2, lambda b: f"{number(b)} bytes in all"),
    (4, 2, lambda b: f"packet number {number(b)}"),
    (6, 2, lambda b: "never cut it into pieces" if b[0] & 64 else "may be cut"),
    (8, 1, lambda b: f"{b[0]} steps left"),
    (9, 1, lambda b: f"the content is {({6: 'TCP', 17: 'UDP', 1: 'ICMP'})[b[0]]}"),
    (10, 2, lambda b: "checksum of the header"),
    (12, 4, lambda b: f"from {socket.inet_ntoa(b)}"),
    (16, 4, lambda b: f"to {socket.inet_ntoa(b)}"),
    (20, 2, lambda b: f"from port {number(b)}"),
    (22, 2, lambda b: f"to port {number(b)}"),
    (24, 2, lambda b: f"{number(b)} bytes for UDP"),
    (26, 2, lambda b: "checksum of everything from the addresses on"),
    (28, 25, lambda b: b.decode()),
]

if __name__ == "__main__":
    for start, size, meaning in FIELDS:
        piece = PACKET[start : start + size]
        shown = piece.hex(" ") if size < 9 else piece[:4].hex(" ") + " …"
        print(f"{start:2}  {shown:14} {meaning(piece)}")
    empty = PACKET[:10] + bytes(2) + PACKET[12:20]
    print("our own checksum of the header:", checksum(empty).hex(" "))
