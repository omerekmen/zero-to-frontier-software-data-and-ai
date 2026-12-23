"""The smallest shell: starts programs, connects them with pipes, and waits for their end."""

import os
import shlex
import sys


def start(words: list[str], source: int, target: int) -> int:
    """Starts a program that reads from `source` and writes to `target`. Returns its number."""
    child = os.fork()  # from here on, there are two processes with the same program
    if child == 0:  # this is the new one
        os.dup2(source, 0)  # what it reads comes from here
        os.dup2(target, 1)  # what it prints goes there
        try:
            os.execvp(words[0], words)  # it becomes the other program, for good
        except OSError as error:
            print(f"{words[0]}: {error.strerror}", file=sys.stderr)
            os._exit(127)
    return child


def run(line: str, target: int = 1) -> int:
    """Runs a line such as `cat rides.csv | sort | head -3`. Returns the last exit status."""
    *first, last = [shlex.split(part) for part in line.split("|")]
    source, children = 0, []
    for words in first:
        end, begin = os.pipe()  # what goes in at the beginning comes out at the end
        children.append(start(words, source, begin))
        os.close(begin)
        source = end
    children.append(start(last, source, target))
    if source != 0:
        os.close(source)
    statuses = [os.waitpid(child, 0)[1] for child in children]
    return os.waitstatus_to_exitcode(statuses[-1])


if __name__ == "__main__":
    for line in sys.stdin:
        if line.strip():
            status = run(line)
            print(f"[{status}]", flush=True)
