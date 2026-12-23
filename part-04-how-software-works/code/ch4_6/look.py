"""What does the phone see of the world? And what changes when a cable breaks?

Needs Linux and the rights of the administrator: sudo python3.15 look.py"""

import time

from internet import Internet, gossip

with Internet() as world:

    def on_the_phone(command: str) -> None:
        print(f"$ {command}\n{world.phone.run(command)}")

    on_the_phone("ping -c 3 server")
    on_the_phone("traceroute -q 1 server")
    print("In the Pyrenees, a digger cuts the cable. The routers tell each other.\n")
    world.pyrenees.cut = True
    gossip(world.routers)
    time.sleep(2)  # the kernel of the server does not like too many questions at once
    on_the_phone("traceroute -q 1 server")
