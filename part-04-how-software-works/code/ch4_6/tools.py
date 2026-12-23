"""Three tools that look at doors and packets.

Needs Linux with tcpdump and netcat, and the rights of the administrator."""

import re
import sys
import time

from internet import Internet
from lossy import bad_luck

with Internet() as world:
    world.entrance.loses = lambda packet: packet[22:24] == (5432).to_bytes(2)
    program = f"{sys.executable} order.py"
    there = world.server.start(f"{program} serve")
    time.sleep(1)
    print("# on the server: who is waiting for visitors?")
    print("$ ss -tln\n" + world.server.run("ss -tln"))
    print("# on the phone: is this door open?")
    for port in (8000, 8001, 5432):
        command = f"nc -v -z -w 3 server {port}"
        print(f"$ {command}\n{world.phone.run(command)}", end="")
    command = "tcpdump -n -c 9 port 8000"
    print(f"\n# on the server: what passes the card?\n$ {command}")
    watcher = world.server.start(command)
    time.sleep(1)
    world.phone.run(f"{program} server")
    for line in watcher.communicate()[0].splitlines():
        if " > " in line:  # we leave out some details
            line = re.sub(r"options \[[^]]*\], |win \d+, ", "", line)
            print(line)
    there.kill()

    world.pyrenees.loses = bad_luck(1)  # percent
    program = f"{sys.executable} lossy.py"
    there = world.server.start(f"{program} server")
    time.sleep(1)
    visitor = world.phone.start(f"{program} cubic")
    time.sleep(10)
    print(
        "\n# on the server, during a long download: how is this connection?\n$ ss -tin"
    )
    words = world.server.run("ss -tinH state established").split()
    known = ("cubic", "rto:", "rtt:", "mss:", "cwnd:", "retrans:", "minrtt:")
    print("   ", *(word for word in words if word.startswith(known)))
    print("   ", "send", words[words.index("send") + 1])
    for running in (visitor, there):
        running.kill()
