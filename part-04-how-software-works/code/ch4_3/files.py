"""A name is not the file. What happens to a file when its name is deleted?"""

import os
import shutil
from pathlib import Path

first, second = Path("trips.log"), Path("archive.log")


def show(what: str, about: os.stat_result) -> None:
    os.sync()
    used = (start - shutil.disk_usage(".").free) / 2**20
    file = f"file {about.st_ino}, {about.st_nlink} names"
    print(f"{what:17} {file}, {used:4.0f} MiB more in use")


os.sync()
start = shutil.disk_usage(".").free
with open(first, "wb") as file:
    file.write(b"x" * (200 * 2**20))
    file.flush()
    show("written", first.stat())
    second.hardlink_to(first)
    show("a second name", second.stat())
    first.unlink()
    show("one name deleted", second.stat())
    second.unlink()
    about = os.fstat(file.fileno())
    show("both deleted", about)
    still = os.readlink(f"/proc/self/fd/{file.fileno()}")
    print("  still open:    ", still.split("/")[-1])
show("closed", about)
