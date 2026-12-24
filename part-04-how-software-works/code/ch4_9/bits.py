"""How long does it take to try all keys, with a million million attempts per second?"""

SPEED = 10**12
UNITS = (("seconds", 1), ("hours", 3600), ("years", 365 * 24 * 3600))

for bits in (40, 56, 80, 128, 256):
    seconds = 2**bits / SPEED
    unit, size = next((u for u in reversed(UNITS) if seconds >= u[1]), UNITS[0])
    print(f"{bits:4} bits: {2**bits:8.1e} keys, {seconds / size:8.2g} {unit}")
