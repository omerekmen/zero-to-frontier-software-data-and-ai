"""How many root servers fit into one old packet? The answer had to be at most 512 bytes."""

from messages import ANSWER, Kind, Message, Record, write


def size(servers: int, room: int = 512, *, both: bool = False) -> int:
    names = [f"{letter}.root-servers.net." for letter in "abcdefghijklmnopqrst"]
    names = names[:servers]
    reply = Message(1, ".", Kind.NS, ANSWER, room=room)
    reply.answers = [Record(".", Kind.NS, 518400, name) for name in names]
    for name in names:
        reply.additional.append(Record(name, Kind.A, 518400, "192.0.2.1"))
        if both:
            reply.additional.append(Record(name, Kind.AAAA, 518400, "2001:db8::1"))
    return len(write(reply))


for servers in (13, 15, 16):
    print(f"{servers} servers with their addresses: {size(servers)} bytes")
print(f"13 servers with old and new addresses: {size(13, 1232, both=True)} bytes")
