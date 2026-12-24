"""Is this the right secret? The time of the answer can tell how much of it was right."""

import hmac
import math
import secrets
import timeit
from collections.abc import Callable

type Test = Callable[[bytes, bytes], bool]


def careless(one: bytes, two: bytes) -> bool:
    """Stops at the first difference, as everybody would do it."""
    if len(one) != len(two):
        return False
    for a, b in zip(one, two, strict=True):
        if a != b:
            return False
    return True


def nanoseconds(test: Test, one: bytes, two: bytes) -> float:
    return timeit.timeit(lambda: test(one, two), number=2_000) / 2_000 * 1e9


secret = secrets.token_bytes(32)
guesses = {
    right: secret[:right] + bytes(byte ^ 1 for byte in secret[right:])
    for right in (0, 8, 16, 24, 32)
}
tests: tuple[Test, Test] = (careless, hmac.compare_digest)
best = {(test, right): math.inf for test in tests for right in guesses}
# The shortest time counts, because all others were disturbed by something. And the cases
# take turns, so that a busy moment of this computer does not hit only one of them.
for _ in range(200):
    for (test, right), before in best.items():
        best[test, right] = min(before, nanoseconds(test, secret, guesses[right]))

print("right bytes at the beginning   careless   compare_digest")
for right in guesses:
    ours, library = (best[test, right] for test in tests)
    print(f"{right:28}{ours:9.0f} ns{library:14.0f} ns")
