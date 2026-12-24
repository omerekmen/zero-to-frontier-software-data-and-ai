"""Two people agree on a secret, and everybody may listen. First with small numbers."""

import math
import secrets
import time
from collections.abc import Callable

PRIME, START = 47, 5  # everybody knows these two

ana, rides = 12, 29  # and these two never leave their owners
from_ana, from_rides = pow(START, ana, PRIME), pow(START, rides, PRIME)
print(f"Ana sends   {START}^{ana} mod {PRIME} = {from_ana}")
print(f"Rides sends {START}^{rides} mod {PRIME} = {from_rides}")
print(
    f"Ana calculates   {from_rides}^{ana} mod {PRIME} = {pow(from_rides, ana, PRIME)}"
)
print(
    f"Rides calculates {from_ana}^{rides} mod {PRIME} = {pow(from_ana, rides, PRIME)}"
)


def listen(prime: int, start: int, seen: int) -> int:
    """The café knows only what was sent. It has to try one number after the other."""
    value, number = 1, 0
    while value != seen:
        value = value * start % prime
        number += 1
    return number


print(
    f"The café tries, and finds Ana's number after {listen(PRIME, START, from_ana)} steps"
)


def seconds(work: Callable[[], object], attempts: int) -> float:
    """The shortest time counts, because all others were disturbed by something."""
    times = []
    for _ in range(attempts):
        begin = time.perf_counter()
        work()
        times.append(time.perf_counter() - begin)
    return min(times)


def ana_needs(prime: int, start: int) -> float:
    """The time for one power, in millionths of a second."""
    numbers = [secrets.randbelow(prime) for _ in range(1000)]
    return seconds(lambda: [pow(start, number, prime) for number in numbers], 20) * 1000


def cafe_needs(prime: int, start: int, seen: int) -> float:
    return seconds(lambda: listen(prime, start, seen), 3)


# The largest primes with so many bits. From each start, one reaches every number.
print("\nbits   Ana needs   the café needs")
for bits, prime, start in (
    (16, 65_521, 17),
    (20, 1_048_573, 2),
    (24, 16_777_213, 5),
    (26, 67_108_859, 2),
):
    secret = prime - 1 - secrets.randbelow(prime // 100)  # far away from the start
    needed = cafe_needs(prime, start, pow(start, secret, prime))
    print(f"{bits:4}{ana_needs(prime, start):9.1f} µs{needed:14.3f} s")
years = 2**256 / (prime / needed) / (365 * 24 * 3600)
print(
    f" 256{ana_needs(2**255 - 19, 2):9.1f} µs   about 10^{math.log10(years):.0f} years"
)
