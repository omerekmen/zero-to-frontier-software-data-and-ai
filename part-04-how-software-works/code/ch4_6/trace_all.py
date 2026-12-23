"""Runs trace.py on the phone of the small internet.

Needs Linux and the rights of the administrator: sudo python3.15 trace_all.py"""

import sys

from internet import Internet

with Internet() as world:
    print(world.phone.run(f"{sys.executable} trace.py server"), end="")
