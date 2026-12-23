"""A second process gets a copy of everything. A second thread works on the same things."""

import os
import threading

rides = [0]


def show(who: str) -> None:
    where = f"process {os.getpid()}, address {id(rides):#x}"
    print(f"{who:18} {where}, rides {rides}", flush=True)


def drive(who: str) -> None:
    rides[0] += 1
    show(who)


show("at the start")
child = os.fork()
if child == 0:
    drive("a second process")
    os._exit(0)
os.waitpid(child, 0)
show("afterwards")
thread = threading.Thread(target=drive, args=("a second thread",))
thread.start()
thread.join()
show("afterwards")
