"""How long does the phone wait when the server is far away?

Builds two computers that exist only inside this one, and a wire of any length between them.
Needs Linux and the rights of the administrator: sudo python far.py"""

import csv
import fcntl
import heapq
import http.client
import itertools
import json
import os
import select
import statistics
import struct
import subprocess
import tempfile
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

import rides

PLACES = {  # kilometres from Madrid; milliseconds for the way there and back, as measured
    # between data centres of Azure in July 2026
    "Same building": (0, 0),
    "Paris": (1_050, 20),
    "Virginia": (6_250, 81),
    "São Paulo": (8_400, 183),
    "Sydney": (17_700, 255),
}
LIGHT = 200  # kilometres per millisecond in a glass fibre
SERVER, PHONE = "10.0.0.1", "10.0.0.2"
STEPS = ["connect", "page", "list", "ride", "list again"]
delay = 0.0  # seconds in one direction


def new_computer(address: str) -> int:
    """From now on, this thread lives on a computer of its own, with one end of a wire."""
    os.unshare(os.CLONE_NEWNET)
    end = os.open("/dev/net/tun", os.O_RDWR)
    fcntl.ioctl(end, 0x400454CA, struct.pack("16sH22x", b"wire", 0x1001))
    command = f"ip address add {address}/24 dev wire && ip link set wire up"
    subprocess.run(command, shell=True, check=True)
    return end


def wire(one: int, other: int) -> None:
    """Everything that goes in at one end comes out at the other end, a little later."""
    on_the_way: list[tuple[float, int, int, bytes]] = []
    number = 0
    while True:
        wait = max(0.0, on_the_way[0][0] - time.perf_counter()) if on_the_way else None
        for end in select.select([one, other], [], [], wait)[0]:
            packet, number = os.read(end, 65536), number + 1
            arrives = time.perf_counter() + delay
            target = other if end == one else one
            heapq.heappush(on_the_way, (arrives, number, target, packet))
        while on_the_way and on_the_way[0][0] <= time.perf_counter():
            _, _, target, packet = heapq.heappop(on_the_way)
            os.write(target, packet)


class QuietDoor(rides.Door):
    def log_message(self, *_: object) -> None:
        """Writes nothing."""


def server(ends: list[int], ready: threading.Barrier) -> None:
    ends.append(new_computer(SERVER))
    door = ThreadingHTTPServer((SERVER, 8000), QuietDoor)
    ready.wait()
    door.serve_forever()


def one_visit() -> list[float]:
    """Opens the page and requests a ride, as page.html does. Returns the time of every step."""
    order = json.dumps({"city": "Madrid", "km": 4.2})
    clock = [time.perf_counter()]
    phone = http.client.HTTPConnection(SERVER, 8000)
    phone.connect()
    clock.append(time.perf_counter())
    for method, path, body in (
        ("GET", "/", None),
        ("GET", "/rides", None),
        ("POST", "/rides", order),
        ("GET", "/rides", None),
    ):
        phone.request(method, path, body)
        phone.getresponse().read()
        clock.append(time.perf_counter())
    phone.close()
    return [1000 * (b - a) for a, b in itertools.pairwise(clock)]


def main() -> None:
    global delay
    ends: list[int] = []
    ready = threading.Barrier(2)
    threading.Thread(target=server, args=(ends, ready), daemon=True).start()
    ready.wait()
    ends.append(new_computer(PHONE))
    threading.Thread(target=wire, args=ends, daemon=True).start()
    rows = []
    print("                 there and back by")
    print("server in          light   network   open the page   request a ride")
    for place, (km, round_trip) in PLACES.items():
        delay = round_trip / 2 / 1000
        visits = [one_visit() for _ in range(21)]
        ms = [statistics.median(step) for step in zip(*visits)]
        opening, riding = sum(ms[:3]), sum(ms[3:])
        way = f"{2 * km / LIGHT:7.0f} ms{round_trip:7} ms"
        print(f"{place:14}{way}{opening:13.1f} ms{riding:14.1f} ms")
        rows += [
            {"place": place, "step": s, "ms": round(t, 2)} for s, t in zip(STEPS, ms)
        ]
    with Path("far.csv").open("w", newline="") as file:
        table = csv.DictWriter(file, ["place", "step", "ms"])
        table.writeheader()
        table.writerows(rows)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        rides.FILE = Path(folder) / "rides.db"
        rides.ask(rides.TABLE)
        main()
