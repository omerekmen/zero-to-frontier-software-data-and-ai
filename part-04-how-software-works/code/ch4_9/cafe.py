"""Ana sits in a café. What can its router read on the way to Rides, and what can it change?

Everything happens inside of this computer: Ana, the café and Rides are three threads."""

import re
import socket
import ssl
import tempfile
import threading
from collections.abc import Callable
from pathlib import Path

from offices import Papers

QUESTION = b"""GET /price?from=Airport&to=Museum HTTP/1.1\r
Host: rides.example\r
Cookie: ticket=old9zykzs97rUZLwkmgwqeVe\r
\r
"""
ANSWER = b"""HTTP/1.1 200 OK\r
Content-Length: 4\r
\r
7.05"""

type Change = Callable[[bytes], bytes]


def rides(door: socket.socket, keys: ssl.SSLContext | None) -> None:
    """The server. It has only one answer."""
    connection, _ = door.accept()
    with connection:
        try:
            talk = (
                keys.wrap_socket(connection, server_side=True) if keys else connection
            )
            if talk.recv(4096):
                talk.sendall(ANSWER)
                talk.recv(4096)
        except OSError:
            pass  # Ana has hung up


class Cafe:
    """Passes on everything between a guest and the world, and keeps a copy."""

    def __init__(self, target: tuple[str, int], change: Change = bytes) -> None:
        self.target, self.change = target, change
        self.door = socket.create_server(("127.0.0.1", 0))
        self.there = self.back = b""
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self) -> None:
        guest, _ = self.door.accept()
        self.world = socket.create_connection(self.target)
        threading.Thread(target=self.answers, args=(guest,), daemon=True).start()
        while data := guest.recv(65_536):
            self.there += data
            self.world.sendall(data)

    def answers(self, guest: socket.socket) -> None:
        while data := self.world.recv(65_536):
            self.back += data
            guest.sendall(self.change(data))


class FalseRides(Cafe):
    """A café that says: I am Rides. It opens every letter, and closes it again."""

    def __init__(
        self, target: tuple[str, int], ours: ssl.SSLContext, real: ssl.SSLContext
    ) -> None:
        self.ours, self.real = ours, real
        super().__init__(target)

    def serve(self) -> None:
        guest, _ = self.door.accept()
        try:
            open_guest = self.ours.wrap_socket(guest, server_side=True)
        except OSError:
            return  # Ana does not believe it
        world = socket.create_connection(self.target)
        with self.real.wrap_socket(
            world, server_hostname="rides.example"
        ) as open_world:
            self.there = open_guest.recv(4096)
            open_world.sendall(self.there)
            self.back = open_world.recv(4096)
            open_guest.sendall(self.back)


def ana(address: tuple[str, int], trust: ssl.SSLContext | None) -> str:
    """Asks for a price. She only sees the way as far as the café."""
    with socket.create_connection(address) as wire:
        try:
            talk = (
                trust.wrap_socket(wire, server_hostname="rides.example")
                if trust
                else wire
            )
            talk.sendall(QUESTION)
            answer = talk.recv(4096)
        except ssl.SSLError as error:
            return re.sub(r"\[SSL.*?\] | \(_ssl.*", "", str(error))
    return answer.decode().rpartition("\r\n")[2]


def readable(data: bytes) -> list[str]:
    """Everything in it that looks like a word."""
    return [word.decode() for word in re.findall(rb"[\w=?&/.,:% -]{8,}", data)]


def scene(
    title: str,
    keys: ssl.SSLContext | None,
    make: Callable[[tuple[str, int]], Cafe],
    trust: ssl.SSLContext | None,
) -> Cafe:
    door = socket.create_server(("127.0.0.1", 0))
    threading.Thread(target=rides, args=(door, keys), daemon=True).start()
    cafe = make(door.getsockname())
    print(f"{title}\n    Ana sees:       {ana(cafe.door.getsockname(), trust)}")
    return cafe


def main(place: str) -> None:
    keys, trust = Papers.new("rides.example").for_openssl(Path(place, "rides"))
    cafes = Papers.new("rides.example", office="Cafe")
    false, _ = cafes.for_openssl(Path(place, "cafe"))
    careless = ssl.create_default_context()
    careless.check_hostname, careless.verify_mode = False, ssl.CERT_NONE

    def cheaper(data: bytes) -> bytes:
        return data.replace(b"7.05", b"1.05")

    def broken(data: bytes) -> bytes:
        """Changes the last byte of the last letter."""
        return data[:-1] + bytes([data[-1] ^ 1])

    cafe = scene("HTTP", None, Cafe, None)
    print(f"    the café reads: {readable(cafe.there)[0]}")
    print(f"                    {readable(cafe.there)[2]}")
    scene(
        "HTTP, and the café changes the answer", None, lambda t: Cafe(t, cheaper), None
    )
    cafe = scene("HTTPS", keys, Cafe, trust)
    print(f"    the café reads: {', '.join(readable(cafe.there))}")
    print(
        f"                    {len(cafe.there):,} bytes there, {len(cafe.back):,} back"
    )
    scene("HTTPS, and the café changes a byte", keys, lambda t: Cafe(t, broken), trust)

    def pretend(target: tuple[str, int]) -> Cafe:
        return FalseRides(target, false, trust)

    cafe = scene(
        "HTTPS, and the café shows a passport of its own", keys, pretend, trust
    )
    print(f"    the café reads: {', '.join(readable(cafe.there)) or 'nothing'}")
    cafe = scene(
        "The same, but Ana does not look at passports", keys, pretend, careless
    )
    print(f"    the café reads: {readable(cafe.there)[0]}")
    print(f"                    {readable(cafe.there)[2]}")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as place:
        main(place)
