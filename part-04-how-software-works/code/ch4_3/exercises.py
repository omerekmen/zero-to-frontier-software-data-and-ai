"""The answers to the exercises 2, 3, 4, 7, 8 and 9. Exercise 8 needs lsof."""

import mmap
import os
import subprocess
import tempfile
import time
from pathlib import Path

import schedule
import shell


def more(line: str) -> int:
    """The smallest shell with `cd` and `>`."""
    line, arrow, name = line.partition(">")
    words = line.split()
    if words[0] == "cd":  # the shell itself must move: a child would only move itself
        os.chdir(words[1])
        return 0
    if not arrow:
        return shell.run(line)
    file = os.open(name.strip(), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o666)
    try:
        return shell.run(line, file)
    finally:
        os.close(file)


print("2.", flush=True)
schedule.show({"a": 4, "b": 1, "c": 3})

print("3. and 4.", flush=True)
here = os.getcwd()
with tempfile.TemporaryDirectory() as folder:
    for line in [
        f"cd {folder}",
        "seq 5 | sort -r > numbers.txt",
        "head -2 numbers.txt",
    ]:
        more(line)
    os.chdir(here)

print("7.")
promised = []
for gibibytes in (6, 6, 6, 100):
    try:
        promised.append(
            mmap.mmap(
                -1, gibibytes * 2**30, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS
            )
        )
        print(f"   {gibibytes} GiB: promised")
    except OSError as error:
        print(f"   {gibibytes} GiB: {error.strerror}")

promised.clear()

print("8.")
with open("trips.log", "wb") as file:
    file.write(b"x" * 2**20)
    file.flush()
    Path("trips.log").unlink()
    command = ["lsof", "+L1", "-p", str(os.getpid())]  # files with less than one name
    found = subprocess.run(command, check=False, capture_output=True, text=True).stdout
for line in found.splitlines():
    if "SIZE" in line or "trips" in line:
        print("  ", " ".join(line.replace(str(Path.cwd()), "...").split()))

print("9.")


def children() -> str:
    """The state and the name of every child that the kernel still knows."""
    table = subprocess.run(
        ["ps", "-o", "pid,stat,comm"], check=False, capture_output=True, text=True
    ).stdout
    rows = [row.split(maxsplit=2) for row in table.splitlines()[1:]]
    return (
        ", ".join(f"{state} {name}" for pid, state, name in rows if int(pid) in born)
        or "none"
    )


born = []
for _ in range(3):
    born.append(os.fork())
    if born[-1] == 0:
        os._exit(0)
time.sleep(0.2)
print("   before waiting:", children())
for child in born:
    os.waitpid(child, 0)
print("   afterwards:    ", children())
