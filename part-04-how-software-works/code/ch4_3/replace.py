"""Two ways to write a new version of a file, while another program reads it all the time."""

import os
import time
from pathlib import Path

PATH = Path("prices.json")
OLD, NEW = b'{"start": 325, "km": 95}' * 2000, b'{"start": 350, "km": 99}' * 2000


def write_over(data: bytes) -> None:
    PATH.write_bytes(data)  # empties the file first, and then fills it


def replace(data: bytes) -> None:
    """The new version gets a name of its own. The last step changes the names, all at once."""
    new = PATH.with_suffix(".new")
    with open(new, "wb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())  # the content is on the disk
    os.replace(new, PATH)  # everybody sees either the old file or the new one
    folder = os.open(PATH.parent, os.O_RDONLY)
    os.fsync(folder)  # and now the new name is on the disk, too
    os.close(folder)


for write in (write_over, replace):
    PATH.write_bytes(OLD)
    writer = os.fork()
    if writer == 0:
        while True:
            for version in (NEW, OLD):
                write(version)
                time.sleep(0.01)
    seen = [PATH.read_bytes() for _ in range(20_000)]
    os.kill(writer, 9)
    os.waitpid(writer, 0)
    broken = sum(data not in (OLD, NEW) for data in seen)
    print(f"{write.__name__:11} {broken:6} of {len(seen)} readers saw a broken file")
    PATH.unlink()
Path("prices.new").unlink(missing_ok=True)
