"""Types the lines of a file into a real shell, and prints what a person would see on the screen.

Usage: python3 play.py SESSION. A line that starts with "<" answers a question of a program,
^C and ^Z press these keys, and an empty line leaves some room.
"""

import os
import pty
import re
import select
import signal
import sys
from pathlib import Path

MARK = "\x1e"  # stands before every prompt, so that this program can recognize it
KEYS = {"^C": b"\x03", "^Z": b"\x1a"}


def read_until(screen: int, *, prompt: bool, silence: float) -> str:
    """Reads what appears, until the shell is ready again, or until nothing more comes."""
    seen = b""
    while select.select([screen], [], [], silence)[0]:
        try:
            seen += os.read(screen, 65536)
        except OSError:  # the shell has ended
            break
        if prompt and seen.endswith((f"{MARK}$ ".encode(), f"{MARK}> ".encode())):
            break
    return seen.decode()


def settle(line: str) -> str:
    """What stands in a line in the end, after programs have written over it."""
    shown: list[str] = []
    without_colours = re.sub(r"\x1b\[[0-9;]*m", "", line)
    for part in without_colours.split("\r"):
        shown[: len(part)] = part
    return "".join(shown).rstrip().expandtabs()


def play(lines: list[str]) -> str:
    child, screen = pty.fork()  # a new process, and a terminal between it and us
    if child == 0:
        # Python ignores this signal, and the shell would inherit the deaf ear.
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
        os.environ |= {"PS1": f"{MARK}$ ", "PS2": f"{MARK}> ", "TERM": "dumb"}
        os.execvp("bash", ["bash", "--noprofile", "--norc", "--noediting", "-i"])
    text = read_until(screen, prompt=True, silence=10)
    for number, line in enumerate(lines):
        if not line:
            text = text.removesuffix(f"{MARK}$ ") + f"\n{MARK}$ "
            continue
        typed = KEYS.get(line) or f"{line.removeprefix('<')}\n".encode()
        os.write(screen, typed)
        next_line = lines[number + 1] if number + 1 < len(lines) else ""
        waits = next_line in KEYS or next_line.startswith("<")
        text += read_until(screen, prompt=not waits, silence=1.5 if waits else 60)
    os.close(screen)
    os.waitpid(child, 0)
    text = text.removesuffix(f"{MARK}$ ").replace(MARK, "")
    return "\n".join(settle(line) for line in text.split("\n"))


if __name__ == "__main__":
    print(play(Path(sys.argv[1]).read_text().splitlines()), end="")
