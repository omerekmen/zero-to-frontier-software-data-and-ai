"""One visitor asks a slow question. What do all the others notice?

Usage, as administrator: python one_slow.py NGINX, a folder with the unpacked image."""

import collections
import sys
import time
from pathlib import Path

from fronts import SETTINGS, ask, nginx, running

OURS = (SETTINGS / "rides.conf").read_text()
USUAL = OURS.replace(" max_fails=5", "").replace(
    "        proxy_next_upstream error;\n", ""
)


def watch(root: Path, settings: str) -> None:
    with running(root, nginx(root, settings)):
        begin = time.perf_counter()
        status = ask("GET", "/slow").status
        print(
            f"  the slow question: {status} after {time.perf_counter() - begin:.1f} s"
        )
        answers: list[int] = []
        for number in range(120):  # ten questions per second, for twelve seconds
            time.sleep(max(0, begin + 4.5 + number / 10 - time.perf_counter()))
            answers.append(ask("GET", "/price").status)
    counts = collections.Counter(answers)
    print("  all the others:   ", *(f"{n} times {what}" for what, n in counts.items()))


if __name__ == "__main__":
    for name, settings in (("as nginx does it usually", USUAL), ("ours", OURS)):
        print(name)
        watch(Path(sys.argv[1]), settings)
