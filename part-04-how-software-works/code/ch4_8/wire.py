"""Two computers inside of this one, and a wire between them (chapter 4.6).

The wire has a length and a width, and sometimes it loses a packet. Needs Linux and the
rights of the administrator."""

import fcntl
import heapq
import itertools
import os
import random
import select
import struct
import subprocess
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SERVER, PHONE = "10.0.0.1", "10.0.0.2"
QUEUE = 0.1  # so many seconds of work may wait in front of the wire


class Computer:
    """A thread that lives in a network of its own. Whatever it opens belongs there."""

    def __init__(self, address: str) -> None:
        self.thread = ThreadPoolExecutor(1)
        self.end = self.do(self.plug_in, address)

    def do[**P, T](self, job: Callable[P, T], *args: P.args, **more: P.kwargs) -> T:
        return self.thread.submit(job, *args, **more).result()

    def plug_in(self, address: str) -> int:
        os.unshare(os.CLONE_NEWNET)
        end = os.open("/dev/net/tun", os.O_RDWR)
        fcntl.ioctl(end, 0x400454CA, struct.pack("16sH22x", b"wire", 0x1001))
        steps = f"ip address add {address}/24 dev wire && ip link set wire up"
        subprocess.run(f"{steps} && ip link set lo up", shell=True, check=True)
        # Nobody should profit or suffer from what happened to the visitor before.
        Path("/proc/sys/net/ipv4/tcp_no_metrics_save").write_text("1")
        return end


class Wire:
    """Everything that goes in at one end comes out at the other end, a little later."""

    def __init__(self) -> None:
        # New computers inherit how TCP slows down. CUBIC is what Linux usually does.
        setting = Path("/proc/sys/net/ipv4/tcp_congestion_control")
        before = setting.read_text()
        setting.write_text("cubic")
        self.server, self.phone = Computer(SERVER), Computer(PHONE)
        setting.write_text(before)
        self.change()
        threading.Thread(target=self.carry, daemon=True).start()

    def change(self, ms: float = 0, mbit: float = 1000, loss: float = 0) -> None:
        """A new wire: milliseconds there and back, and which part of the packets it loses."""
        self.length, self.width, self.loss = ms / 2000, mbit * 1e6, loss
        self.packets = self.lost = 0

    def carry(self) -> None:
        ends = {self.server.end: self.phone.end, self.phone.end: self.server.end}
        free_at = dict.fromkeys(ends, 0.0)
        on_the_way: list[tuple[float, int, int, bytes]] = []
        numbers = itertools.count()
        while True:
            now = time.perf_counter()
            while on_the_way and on_the_way[0][0] <= now:
                _, _, target, packet = heapq.heappop(on_the_way)
                os.write(target, packet)
            wait = on_the_way[0][0] - time.perf_counter() if on_the_way else None
            for end in select.select(ends, [], [], wait and max(0, wait))[0]:
                packet = os.read(end, 65_536)
                now = time.perf_counter()
                begins = max(now, free_at[end])  # others are waiting, too
                self.packets += 1
                if random.random() < self.loss or begins - now > QUEUE:
                    self.lost += 1
                    continue
                free_at[end] = begins + 8 * len(packet) / self.width
                arrives = free_at[end] + self.length
                entry = arrives, next(numbers), ends[end], packet
                heapq.heappush(on_the_way, entry)
