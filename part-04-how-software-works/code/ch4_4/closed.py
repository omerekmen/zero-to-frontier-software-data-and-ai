"""Closes a terminal window while programs still run in it, and looks who is left.

Python plays the window: it opens a terminal, types into a shell, and closes the terminal."""

import os
import pty
import subprocess
import time

ORDERS = [
    "sleep 1001 &",
    "nohup sleep 1002 > /dev/null 2>&1 &",
    "tmux new-session -d sleep 1003",
]


def show(moment: str) -> None:
    found = subprocess.check_output(["pgrep", "-a", "sleep"], text=True).splitlines()
    print(moment, *(line.split(maxsplit=1)[1] for line in found), sep="\n   ")


shell, window = pty.fork()
if shell == 0:
    os.execvp("bash", ["bash", "--norc", "-i"])
for order in ORDERS:
    os.write(window, f"{order}\n".encode())
time.sleep(1.5)
show("The window is open")
os.close(window)  # now the shell gets the signal HUP, and passes it on to its programs
os.waitpid(shell, 0)
time.sleep(0.5)
show("The window is closed")
