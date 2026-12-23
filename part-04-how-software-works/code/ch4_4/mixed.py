"""Two programs write into the same pipe at the same moment. Do their lines stay whole?"""

import os

LINES = 20_000


def broken(length: int, flush: bool) -> int:
    """Starts two writers, and counts the lines that arrive in pieces or mixed."""
    end, begin = os.pipe()
    for letter in "ab":
        if os.fork() == 0:
            with open(begin, "w") as pipe:  # like print: with a buffer before the pipe
                for _ in range(LINES):
                    print(letter * (length - 1), file=pipe, flush=flush)
            os._exit(0)
    os.close(begin)
    whole = {letter * (length - 1) + "\n" for letter in "ab"}
    with open(end) as pipe:
        count = sum(line not in whole for line in pipe)
    os.wait()
    os.wait()
    return count


for length, flush in ((60, False), (60, True), (4096, True), (5000, True)):
    way = "line by line" if flush else "through a buffer"
    count = broken(length, flush)
    print(f"{length:4} bytes, {way:17}{count:5} of {2 * LINES} are broken")
