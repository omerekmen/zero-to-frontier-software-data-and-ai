"""Our name server in Python, with a hundred thousand names, for the program load."""

import time

from messages import Kind, Record
from name_server import Door, answer
from zones import Zone

zone = Zone("example.")
start = Record("example.", Kind.SOA, 60, "a.nic.example. mail.example. 1 1 1 1 1")
zone.add(start)
for number in range(100_000):
    address = f"10.{number >> 16}.{number >> 8 & 255}.{number & 255}"
    zone.add(Record(f"c{number}.example.", Kind.A, 3600, address))
door = Door("127.0.0.9", lambda question: answer([zone], question), port=5301)
print("ready", flush=True)
time.sleep(60)
