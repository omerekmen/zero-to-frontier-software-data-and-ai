"""What does it mean when `sendall` has returned?"""

import socket
import time


def connect() -> tuple[socket.socket, socket.socket]:
    with socket.create_server(("localhost", 0)) as door:
        phone = socket.create_connection(door.getsockname())
        return phone, door.accept()[0]


phone, server = connect()
phone.settimeout(1)
sent = 0
try:
    while True:
        sent += phone.send(bytes(1000))  # the server never reads anything
except TimeoutError:
    print(f"{sent / 1e6:.1f} MB are sent, and no program has read a single byte")

phone, server = connect()
server.close()  # the program at the other side has ended
time.sleep(0.1)
for number in (1, 2):
    try:
        phone.sendall(b"Lisbon 4.2\n")
        print(f"order {number}: sent without an error")
    except OSError as error:
        print(f"order {number}: {error}")
    time.sleep(0.1)
