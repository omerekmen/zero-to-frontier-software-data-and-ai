"""Names or numbers? The same ride in JSON, and in the way of Protocol Buffers."""

import json
from gzip import compress

type Value = int | str | bytes  # bytes are a message inside of a message
type Raw = int | bytes


def varint(number: int) -> bytes:
    """Seven bits in every byte. The eighth one says that there is more."""
    out = bytearray()
    while number > 127:
        out.append(number & 127 | 128)
        number >>= 7
    return bytes([*out, number])


def write(fields: dict[int, Value]) -> bytes:
    """For every field its number, its kind (0 or 2), and then the thing itself."""
    out = b""
    for number, value in fields.items():
        if isinstance(value, int):
            out += varint(number << 3) + varint(value)
        else:
            data = value.encode() if isinstance(value, str) else value
            out += varint(number << 3 | 2) + varint(len(data)) + data
    return out


def read(data: bytes) -> dict[int, Raw]:
    """The kind says how long a field is. So one can also step over an unknown one."""
    fields: dict[int, Raw] = {}
    bytes_ = iter(data)

    def number() -> int:
        found = shift = 0
        for byte in bytes_:
            found |= (byte & 127) << shift
            shift += 7
            if byte < 128:
                break
        return found

    while tag := number():
        if tag & 7 == 0:
            fields[tag >> 3] = number()
        else:
            size = number()
            fields[tag >> 3] = bytes(next(bytes_) for _ in range(size))
    return fields


def old_phone(data: bytes) -> str:
    """It was built when there were three fields: 1 number, 2 cents, 3 guest."""
    ride = read(data)
    number, cents, guest = ride.get(1, 0), ride.get(2, 0), ride.get(3, b"")
    match number, cents, guest:
        case int(), int(), bytes():
            return f"{guest.decode()}, ride {number}, {cents / 100:.2f} EUR"
    raise ValueError("this is not a ride")


def many() -> None:
    """A thousand rides, as they stand on the pages of the door."""
    states = ["waiting", "on_the_way", "arrived", "cancelled"]
    rides = [
        {
            "number": str(number),
            "state": states[number % 4],
            "from": "station",
            "to": ("castle", "airport")[number % 2],
            "price": {"amount": 325 + number * 7 % 900, "currency": "EUR"},
            "asked_at": f"2026-12-18T{number // 60:02}:{number % 60:02}:00Z",
        }
        for number in range(1, 1_001)
    ]
    begin = 1_797_552_000  # the same evening in seconds since 1970
    lines = [
        write(
            {
                1: number,
                2: number % 4,
                3: "station",
                4: ("castle", "airport")[number % 2],
                5: 325 + number * 7 % 900,
                6: "EUR",
                7: begin + number * 60,
            }
        )
        for number in range(1, 1_001)
    ]
    text = json.dumps(rides).encode()
    wire = b"".join(varint(1 << 3 | 2) + varint(len(line)) + line for line in lines)
    print("a thousand rides            bytes    squeezed")
    for name, data in (("with names, JSON", text), ("with numbers", wire)):
        print(f"  {name:22}{len(data):9,}{len(compress(data, 6, mtime=0)):12,}")


def main() -> None:
    ride: dict[int, Value] = {1: 17, 2: 525, 3: "ana"}
    text = json.dumps({"number": 17, "cents": 525, "guest": "ana"})
    print(f"with names    {text}  {len(text)} bytes")
    print(f"with numbers  {write(ride).hex(' ')}  {len(write(ride))} bytes\n")
    news: dict[str, dict[int, Value]] = {
        "nothing is new": ride,
        "a new field, number 4": {**ride, 4: 2},
        "cents are gone": {1: 17, 3: "ana"},
        "number 2 now means seats": {1: 17, 2: 2, 3: "ana", 4: 525},
    }
    print("the old phone reads what the new door writes")
    for what, fields in news.items():
        print(f"  {what:26}{old_phone(write(fields))}")
    print()
    many()


if __name__ == "__main__":
    main()
