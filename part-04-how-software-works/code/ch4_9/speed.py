"""The same letters with Python by hand, with our Rust crate, and with OpenSSL.

Usage: python speed.py PROGRAM. This is the program speed of the crate seal."""

import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import tls
from chacha import seal
from cost import shake_hands, write
from offices import Papers

SIZES = (100, 16_384)


def by_hand(size: int) -> float:
    times = []
    for number in range(40):
        begin = time.perf_counter()
        seal(b"k" * 32, number.to_bytes(12), bytes(size))
        times.append(time.perf_counter() - begin)
    return min(times)


def in_rust() -> list[float]:
    run = subprocess.run([sys.argv[1]], capture_output=True, text=True, check=True)
    return [float(time) / 1e6 for time in re.findall("closed in ([0-9.]+)", run.stdout)]


def handshake(papers: Papers) -> float:
    """Our own TLS on both sides. The work of both together."""
    here, there = socket.socketpair()
    args = (here, papers.chain, papers.secret)
    server = threading.Thread(target=tls.accept, args=args)
    begin = time.process_time()
    server.start()
    tls.connect(there, "rides.example", [papers.root])
    server.join()
    return time.process_time() - begin


with tempfile.TemporaryDirectory() as place:
    papers, folder = Papers.new("rides.example"), Path(place)
    cipher = "TLS_CHACHA20_POLY1305_SHA256"
    print("                 100 bytes   16,384 bytes   one second is enough for")
    for name, times in (
        ("Python by hand", [by_hand(size) for size in SIZES]),
        ("Rust by hand", in_rust()),
        ("OpenSSL", [write(papers, folder, cipher, size) for size in SIZES]),
    ):
        short, long = times
        print(
            f"{name:15}{short * 1e6:8.1f} µs{long * 1e6:12,.0f} µs"
            f"{SIZES[1] / long / 1e6:20,.1f} MB"
        )
    ours = min(handshake(papers) for _ in range(10))
    keys, trust = papers.for_openssl(folder)
    pairs = [shake_hands(keys, trust) for _ in range(100)]
    theirs = min(server.work + visitor.work for server, visitor in pairs)
    print(
        f"a handshake: {ours * 1000:.0f} ms by hand, {theirs * 1000:.1f} ms with OpenSSL"
    )
