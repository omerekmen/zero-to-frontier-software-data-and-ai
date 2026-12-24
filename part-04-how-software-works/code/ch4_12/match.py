"""Does a name fit a pattern, as in the shell? And why a pattern can stop a whole server."""

import re
import time
from functools import cache

calls = 0


def fits(pattern: str, text: str) -> bool:
    """? is any letter, and * is any number of any letters."""
    global calls
    calls += 1
    if not pattern:
        return not text
    if pattern[0] == "*":  # the star takes nothing, or one letter and stays
        return fits(pattern[1:], text) or (text != "" and fits(pattern, text[1:]))
    return text != "" and pattern[0] in ("?", text[0]) and fits(pattern[1:], text[1:])


def fits_with_memory(pattern: str, text: str) -> tuple[bool, int]:
    """The same three rules, but every pair of rests is examined only once."""

    @cache
    def fits(p: int, t: int) -> bool:  # what is left from here on?
        if p == len(pattern):
            return t == len(text)
        if pattern[p] == "*":
            return fits(p + 1, t) or (t < len(text) and fits(p, t + 1))
        return t < len(text) and pattern[p] in ("?", text[t]) and fits(p + 1, t + 1)

    return fits(0, 0), fits.cache_info().misses


def seconds(pattern: str, text: str) -> float:
    ready = re.compile(pattern)
    begin = time.perf_counter()
    ready.fullmatch(text)
    return time.perf_counter() - begin


if __name__ == "__main__":
    for pattern, text in (
        ("*.py", "rides.py"),
        ("r?des*", "rides.py"),
        ("*.rs", "a.py"),
    ):
        print(f"{pattern:8}{text:10}{fits(pattern, text)}")

    print("\nThe pattern *a*a*a*a*b, and a name that is only made of a:")
    print("letters        calls   with memory")
    for letters in (10, 20, 40):
        calls = 0
        text = "a" * letters
        assert fits("*a*a*a*a*b", text) is fits_with_memory("*a*a*a*a*b", text)[0]
        print(f"{letters:7}{calls:13,}{fits_with_memory('*a*a*a*a*b', text)[1]:14,}")

    print("\nThe module re, with (a+)+b and with (?>a+)+b:")
    for letters in (20, 22, 24, 26):
        slow, quick = (seconds(p, "a" * letters) for p in (r"(a+)+b", r"(?>a+)+b"))
        print(f"{letters:7} letters{slow * 1e3:10.0f} ms{quick * 1e6:8.0f} µs")
