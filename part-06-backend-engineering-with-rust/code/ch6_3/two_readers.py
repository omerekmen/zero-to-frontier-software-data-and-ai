"""Two readers, one row of signs. One looks at the count, the other one at the pieces.

    python two_readers.py

In front of many houses there is a porter. He reads every letter, and lets only some of them
through. Behind him, the house reads the same signs once more. Both are only functions here.
"""

END = b"\r\n\r\n"
HIDDEN = b"GET /office/bills HTTP/1.1\r\nhost: rides\r\n\r\n"
REST = b"0\r\n\r\n" + HIDDEN
ROW = (
    b"POST /things/3/bring HTTP/1.1\r\nhost: rides\r\n"
    + f"content-length: {len(REST)}\r\n".encode()
    + b"transfer-encoding: chunked\r\n\r\n"
    + REST
)


def porter(row: bytes) -> list[bytes]:
    """He knows only the count. The field about pieces is new to him, so he passes over it."""
    letters = []
    while row:
        head, _, row = row.partition(END)
        fields = dict(line.split(b": ", 1) for line in head.split(b"\r\n")[1:])
        count = int(fields.get(b"content-length", 0))
        letters.append(head.split(b"\r\n")[0])
        row = row[count:]
    return letters


def house(row: bytes) -> list[bytes]:
    """It knows both. If there are pieces, the count does not matter to it."""
    letters = []
    while row:
        head, _, row = row.partition(END)
        fields = dict(line.split(b": ", 1) for line in head.split(b"\r\n")[1:])
        letters.append(head.split(b"\r\n")[0])
        if fields.get(b"transfer-encoding") == b"chunked":
            size = -1
            while size:
                line, _, row = row.partition(b"\r\n")
                size = int(line, 16)
                row = row[size + 2 :]
        else:
            row = row[int(fields.get(b"content-length", 0)) :]
    return letters


def strict(row: bytes) -> list[bytes]:
    """It does not guess: a count and pieces together are no letter."""
    head = row.partition(END)[0].lower()
    if b"\r\ncontent-length:" in head and b"\r\ntransfer-encoding:" in head:
        return [b"400: I cannot read this"]
    return house(row)


if __name__ == "__main__":
    print(ROW.decode().replace("\r\n", "\n"))
    for reader in (porter, house, strict):
        print(
            f"{reader.__name__:<8}",
            " | ".join(letter.decode() for letter in reader(ROW)),
        )
