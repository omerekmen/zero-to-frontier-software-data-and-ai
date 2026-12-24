"""An answer that does not fit into one packet."""

import socket
import subprocess

from ask import ask
from messages import TRUNCATED, Kind, Message, Record, read, write
from name_server import PORT, Door, answer
from zones import Zone

NAME, SERVER = "houses.test.", "127.0.0.6"
zone = Zone(NAME)
zone.add(Record(NAME, Kind.SOA, 60, "ns1.houses.test. mail.houses.test. 1 1 1 1 1"))
for number in range(40):  # one text for each service that wants to know who we are
    zone.add(
        Record(NAME, Kind.TXT, 60, f'"some-service-{number}-verification=4f1d2c7a90"')
    )

door = Door(SERVER, lambda question: answer([zone], question))
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as line:
    line.sendto(write(Message(1, NAME, Kind.TXT, room=1232)), (SERVER, PORT))
    data = line.recv(4096)
cut = bool(read(data).flags & TRUNCATED)
print(f"UDP: {len(data)} bytes, too long and therefore empty: {cut}")

reply = ask(SERVER, NAME, Kind.TXT)
print(f"TCP: {len(write(reply))} bytes with {len(reply.answers)} records")

command = ["dig", "-p", str(PORT), f"@{SERVER}", NAME, "TXT"]
done = subprocess.run(command, capture_output=True, text=True, check=True)
for text in done.stdout.splitlines():
    if text.startswith((";; Truncated", ";; SERVER", ";; MSG")):
        print("dig:", text)
door.close()
