"""Looks into the memory of a real dictionary: which hook leads to which entry?

It reads what dictobject.c of CPython 3.15 writes, so it works only with this version."""

import ctypes
import sys

from hooks import THINGS

KEYS, SIZE, INDICES = 32, 8, 32  # where these things stand, in bytes


def hooks(table: dict[int, str]) -> list[int]:
    """The number of the entry behind each hook, or -1 if the hook is empty."""
    keys = ctypes.c_void_p.from_address(id(table) + KEYS).value
    assert keys
    size = 1 << ctypes.c_uint8.from_address(keys + SIZE).value
    return list((ctypes.c_int8 * size).from_address(keys + INDICES))


def way(key: int, size: int, looks: int) -> list[int]:
    """The hooks that Python tries for a key, one after the other."""
    rest = hash(key)
    places = [rest % size]
    while len(places) < looks:
        rest >>= 5
        places.append((5 * places[-1] + rest + 1) % size)
    return places


if __name__ == "__main__":
    assert sys.version_info[:2] == (3, 15)
    table: dict[int, str] = {}
    for number, name in THINGS.items():
        table[number] = name
        if len(table) >= 5:
            print(f"{len(table)} entries, and {len(hooks(table))} hooks:")
            print("  hooks  ", *("." if n < 0 else n for n in hooks(table)))
    print("  entries", *(f"{n}: {name}" for n, name in enumerate(table.values())))
    for number, name in THINGS.items():
        place = hooks(table).index(list(table).index(number))
        looks = next(n for n in range(1, 9) if way(number, 16, n)[-1] == place)
        print(f"  {number} {name:9} tries", *way(number, 16, looks))
