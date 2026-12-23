"""TCP carries bytes, one after the other. It knows nothing of messages."""

import socket
from threading import Thread

ORDERS = [b"Lisbon 4.2", b"Madrid 3.1", b"Porto 7.5"]
LARGEST = 1_000_000  # nobody may ask us for more memory than this


def connect() -> tuple[socket.socket, socket.socket]:
    with socket.create_server(("localhost", 0)) as door:
        phone = socket.create_connection(door.getsockname())
        return phone, door.accept()[0]


def send(connection: socket.socket, message: bytes) -> None:
    """Writes the length in front of the message, always with four bytes."""
    connection.sendall(len(message).to_bytes(4) + message)


def exactly(connection: socket.socket, size: int) -> bytes:
    """Reads on until all bytes are there."""
    data = b""
    while len(data) < size:
        piece = connection.recv(size - len(data))
        if not piece:
            raise ConnectionError("the line went dead in the middle of a message")
        data += piece
    return data


def receive(connection: socket.socket) -> bytes:
    size = int.from_bytes(exactly(connection, 4))
    if size > LARGEST:
        raise ValueError(f"a message of {size} bytes? No, thank you")
    return exactly(connection, size)


def careless() -> None:
    phone, server = connect()
    with phone, server:
        for order in ORDERS:
            phone.sendall(order)
        print(f"sent {len(ORDERS)} orders, received: {server.recv(1000)!r}")
    phone, server = connect()
    with phone, server:
        Thread(target=phone.sendall, args=(bytes(300_000),)).start()
        sizes: list[int] = []
        while sum(sizes) < 300_000:
            sizes.append(len(server.recv(300_000)))
        print(f"sent 300000 bytes, received pieces of: {sizes}")


def careful() -> None:
    messages = [*ORDERS, bytes(300_000)]
    phone, server = connect()

    def send_all() -> None:
        for message in messages:
            send(phone, message)
        phone.sendall(b"GET / HTTP/1.1\r\n")  # somebody who speaks another language

    with phone, server:
        Thread(target=send_all).start()
        for _ in messages:
            message = receive(server)
            print(message.decode() if len(message) < 100 else f"{len(message)} bytes")
        try:
            receive(server)
        except ValueError as error:
            print(error)


if __name__ == "__main__":
    careless()
    print("\nwith the length in front:")
    careful()
