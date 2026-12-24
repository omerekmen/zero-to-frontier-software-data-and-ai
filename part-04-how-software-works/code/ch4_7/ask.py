"""A small dig: python ask.py NAME [KIND] [SERVER] sends one question."""

import random
import socket
import struct
import sys
from contextlib import suppress

import messages
from messages import Code, Kind, Message
from name_server import PORT


def ask(
    server: str, name: str, kind: int, *, flags: int = 0, port: int = PORT
) -> Message:
    """Asks with UDP, and once more with TCP if the answer was too long."""
    question = Message(random.randrange(65536), name, kind, flags, room=1232)
    data = messages.write(question)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as line:
        line.settimeout(1)
        line.connect((server, port))  # from now on, the kernel drops all other senders
        line.send(data)
        reply = wait_for(question, line)
    if reply.flags & messages.TRUNCATED:
        with socket.create_connection((server, port), timeout=1) as line:
            line.sendall(struct.pack(">H", len(data)) + data)
            with line.makefile("rb") as stream:
                size = int.from_bytes(stream.read(2))
                reply = messages.read(stream.read(size))
    return reply


def wait_for(question: Message, line: socket.socket) -> Message:
    for _ in range(100):  # strangers may send us other things, or rubbish
        with suppress(ValueError):
            reply = messages.read(line.recv(4096))
            if fits(question, reply):
                return reply
    raise TimeoutError("nothing but foreign answers")


def fits(question: Message, reply: Message) -> bool:
    """Is this really the answer to my question?"""
    mine = (question.number, question.name, question.kind)
    same = (reply.number, reply.name, reply.kind) == mine
    return same and bool(reply.flags & messages.ANSWER)


def show(reply: Message) -> None:
    owner = reply.flags & messages.AUTHORITATIVE
    print(Code(reply.code).name + (", from the owner" if owner else ""))
    for title in ("answers", "authority", "additional"):
        for record in getattr(reply, title):
            print(f"  {title:12}{record}")


if __name__ == "__main__":
    name, *rest = sys.argv[1:]
    kind, server = [*rest, *["A", "127.0.0.1"][len(rest) :]]
    name = name.lower().rstrip(".") + "."
    show(ask(server, name, Kind[kind], flags=messages.DESIRED))
