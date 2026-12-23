"""One address, two processes, two places. Linux shows only to root where a page really lies."""

import ctypes
import mmap
import os

PAGE = 4096


def frame(address: int) -> int:
    """The page table of this process says in which frame of the real memory a page lies."""
    with open("/proc/self/pagemap", "rb", buffering=0) as table:
        table.seek(address // PAGE * 8)  # one entry of 8 bytes for every page
        entry = int.from_bytes(table.read(8), "little")
    return entry % 2**55 if entry >> 63 else 0


def show(who: str) -> None:
    real = frame(address) * PAGE + address % PAGE
    where = f"address {address:#x} -> {real:#011x}"
    print(f"{who:28} {where}, there: {page[0x5E0]}", flush=True)


page = mmap.mmap(-1, PAGE, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS)
page[0x5E0] = 61  # a place somewhere inside the page
address = ctypes.addressof(ctypes.c_char.from_buffer(page)) + 0x5E0

print(f"page {address // PAGE:#x}, position {address % PAGE:#x}")
show("the first process")
child = os.fork()
if child == 0:
    show("a copy of it")
    page[0x5E0] = 95
    show("the copy, after writing")
    os._exit(0)
os.waitpid(child, 0)
show("the first process afterwards")
