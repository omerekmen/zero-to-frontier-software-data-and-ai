"""Which way do my packets take? Usage on Linux: python3.15 trace.py ADDRESS"""

import select
import socket
import sys
import time


def who_complains(address: str, steps: int) -> tuple[str, float] | None:
    """Sends a packet that may take only so many steps, and waits for the complaint."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
        sender.setsockopt(socket.IPPROTO_IP, socket.IP_TTL, steps)
        sender.setsockopt(socket.IPPROTO_IP, socket.IP_RECVERR, 1)  # keep complaints
        start = time.perf_counter()
        sender.sendto(b"", (address, 33434))  # hopefully nobody listens at this port
        ear = select.poll()
        ear.register(sender, 0)
        if not ear.poll(1000):
            return None
        _, [(_, _, complaint)], _, _ = sender.recvmsg(0, 100, socket.MSG_ERRQUEUE)
        ms = 1000 * (time.perf_counter() - start)
        return socket.inet_ntoa(complaint[20:24]), ms


if __name__ == "__main__":
    goal = socket.gethostbyname(sys.argv[1])
    for steps in range(1, 31):
        if (found := who_complains(goal, steps)) is None:
            print(f"{steps:2}  *")
            continue
        router, ms = found
        print(f"{steps:2}  {socket.getfqdn(router):8}{router:15}{ms:5.1f} ms")
        if router == goal:
            break
