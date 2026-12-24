"""The answers that can be calculated or tried out."""

import socket

from client import Reply
from hpack import Table, read_headers
from memory import Memory
from web import Refused, Stream, read_chunks

print("4. bytes of Olá:", len("Olá".encode()))


def chunks(data: bytes) -> bytes:
    stream = Stream(socket.socket())
    stream.rest = data
    return b"".join(read_chunks(stream))


print("5. right:", chunks(b"6\r\nRides \r\n5\r\nworks\r\n0\r\n\r\n").decode())
try:
    chunks(b"5\r\nRides \r\n5\r\nworks\r\n0\r\n\r\n")
except Refused as refusal:
    print("   wrong:", refusal)

second = 0.0
travels = "nothing"


def ask(path: str, headers: dict[str, str]) -> Reply:
    global travels
    travels = "304, without a body" if "If-None-Match" in headers else "200, the page"
    rules = {"cache-control": "max-age=60", "etag": '"7"'}
    return Reply(int(travels[:3]), rules, b"")


memory = Memory(ask, lambda: second)
for second in (0, 30, 70, 100, 140):
    travels = "nothing"
    memory.get("/")
    print(f"8. second {second:3}: {travels}")

files = 31
print("9. trips:", 1 + -(-files // 6), "and", 2)

table = Table()
print("10.", read_headers(bytes.fromhex("828684"), table))

for share in (0.95, 0.99):
    print(f"13. {share:.0%}: {2000 * (1 - share):.0f} questions a second")
