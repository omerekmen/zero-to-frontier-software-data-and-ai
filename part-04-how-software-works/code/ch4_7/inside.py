"""What a computer does before the first question leaves it. Needs sudo and strace."""

import re
import subprocess
import sys

from messages import kind_name
from world import FILES, move_in, run

OWN_LINE = "127.0.0.1 localhost\n127.0.0.1 rides.example\n"
COMPANY = "nameserver 127.0.0.53\nsearch rides.example\n"
CLUSTER = (
    "nameserver 127.0.0.53\n"
    "search shop.svc.cluster.local svc.cluster.local cluster.local\n"
    "options ndots:5\n"
)


def trace() -> None:
    """Which files are read, and who is asked?"""
    calls = "trace=openat,connect"
    command = ["getent", "ahostsv4", "rides.example"]
    text, _ = run(["strace", "-e", calls, *command])
    print("$", *command)
    for line in text.splitlines():
        if found := re.match(r'openat\(\w+, "(/etc/(?!ld)[^"]+)".*= \d', line):
            print("    reads", found[1])
        elif found := re.search(r'port=htons\(53\).*?"([\d.]+)"', line):
            print("    asks", found[1])
    print("    knows", text.split()[0])


def look(title: str, command: str) -> None:
    text, heard = run(command.split())
    print(f"{title}\n    $ {command}\n    {' '.join(text.split()[:1])}")
    print(f"    questions to the resolver: {len(heard)}")
    for name, kind in heard:
        print(f"        {name} {kind_name(kind)}")


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["trace"]:
            move_in(FILES)
            trace()
        case ["hosts"]:
            move_in(FILES | {"/etc/hosts": OWN_LINE})
            look("With an own line in /etc/hosts:", "getent ahostsv4 rides.example")
            look("dig does not read this file:", "dig +short rides.example")
        case ["search"]:
            move_in(FILES | {"/etc/resolv.conf": COMPANY})
            look("With the line 'search rides.example':", "getent ahostsv4 api")
        case ["cluster"]:
            move_in(FILES | {"/etc/resolv.conf": CLUSTER})
            look("With the settings of a cluster:", "getent ahostsv4 rides.houses.test")
            look("With a dot at the end:", "getent ahostsv4 rides.houses.test.")
        case _:
            for part in ("trace", "hosts", "search", "cluster"):
                subprocess.run([sys.executable, __file__, part], check=True)
