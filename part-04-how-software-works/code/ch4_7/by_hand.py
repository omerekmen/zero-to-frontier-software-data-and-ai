"""One question and one answer, byte by byte, without any help."""

import socket

from name_server import PORT
from world import World

QUESTION = bytes.fromhex(
    "1a2b"  # a number, so that I recognise the answer
    "0100"  # this is a question, and please find out the whole way for me
    "0001 0000 0000 0000"  # one question, no answers, nothing else
    "05 72 69 64 65 73"  # 5 letters: rides
    "07 65 78 61 6d 70 6c 65"  # 7 letters: example
    "00"  # the name ends here
    "0001 0001"  # kind A, in the internet
)

PARTS = [
    (2, "the same number"),
    (2, "an answer, from the owner of the zone, without an error"),
    (8, "one question, one answer, nothing else"),
    (15, "rides, example, end"),
    (4, "kind A, in the internet"),
    (2, "a name: go to byte 12 and read there"),
    (4, "kind A, in the internet"),
    (4, "you may remember this for 3600 seconds"),
    (2, "four bytes follow"),
    (4, "198.51.100.10"),
]

with World(), socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as line:
    line.sendto(QUESTION, ("127.0.0.5", PORT))
    answer, _ = line.recvfrom(512)

print(f"The question has {len(QUESTION)} bytes, and the answer {len(answer)}:")
place = 0
for length, meaning in PARTS:
    part = answer[place : place + length]
    print(f"{place:4}  {part.hex(' '):46}{meaning}")
    place += length
assert place == len(answer)
print("The last four as numbers:", *answer[-4:])
