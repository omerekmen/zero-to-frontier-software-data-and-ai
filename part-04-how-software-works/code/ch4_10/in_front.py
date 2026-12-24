"""What happens in front of the door while the program is busy with something else?"""

import socket
import subprocess
import threading
import time
from pathlib import Path

PORT, ROOM = 8000, 4
ADDRESS = ("127.0.0.1", PORT)


def turned_away() -> int:
    """How often has the kernel found a full queue since the computer was started?"""
    lines = Path("/proc/net/netstat").read_text().splitlines()
    names, values = (line.split() for line in lines[:2])
    return int(values[names.index("ListenOverflows")])


def visit(number: int, patience: float) -> None:
    begin = time.perf_counter()
    try:
        line = socket.create_connection(ADDRESS, patience)
    except TimeoutError:
        print(f"  visitor {number} still waits after {patience * 1000:.0f} ms")
        return
    connected = (time.perf_counter() - begin) * 1000
    line.sendall(b"Lisbon 6.4\n")
    print(f"  visitor {number} is connected after {connected:.0f} ms, and has asked")
    visitors.append(line)


visitors: list[socket.socket] = []

if __name__ == "__main__":
    door = socket.create_server(ADDRESS, backlog=ROOM)
    socket.getaddrinfo(*ADDRESS)  # loads what the first visitor would wait for
    print("The program has opened its door, but it does not call accept:")
    before = turned_away()
    for number in range(1, 7):
        visit(number, 0.5)
    report = subprocess.check_output(["ss", "-ltnH", f"sport = {PORT}"], text=True)
    state, waiting, room, name = report.split()[:4]
    print(f"  ss says: {state} on {name}, Recv-Q {waiting}, Send-Q {room}")
    print("  the kernel has ignored a visitor", turned_away() - before, "time")

    print("Now it begins to accept, 300 ms after the next visitor has come:")
    late = threading.Thread(target=visit, args=(7, 10))
    late.start()
    time.sleep(0.3)
    for _ in range(ROOM + 1):
        guest, address = door.accept()
        assert guest.recv(100) == b"Lisbon 6.4\n"  # was here before we were
    print("  the queue is empty after 300 ms")
    late.join()
