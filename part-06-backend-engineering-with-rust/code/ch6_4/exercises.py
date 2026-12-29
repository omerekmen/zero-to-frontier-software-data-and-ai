"""The answers that one can compute. The numbers belong to the exercises of the chapter."""

import random
from collections.abc import Iterator
from time import sleep

import grpc

from frames import Frame
from houses import House, opened
from phone import badge, phone, why
from promise import lost_pb2 as say

SECONDS, HOTELS = 86_400, 1_000


def third() -> None:
    """A message by hand, and what it would be with an int32."""
    ana = say.BringThingRequest(thing="6", ring="Ana", floor=-1).SerializeToString()
    print("3. ", ana.hex(" "), f"({len(ana)} signs)")
    minus_one = (1 << 64) - 1  # an int32 is written as if it had 64 bits
    signs = []
    while minus_one > 127:
        signs.append(minus_one & 127 | 128)
        minus_one >>= 7
    long = bytes([0x18, *signs, minus_one])
    print("4. ", long.hex(" "), f"({len(long)} signs, and not 2)")
    costa = say.BringThingRequest.FromString(bytes.fromhex("0a0231351205436f737461"))
    print("5. ", str(costa).replace("\n", ", ") + f"a floor: {costa.HasField('floor')}")
    letter = b"\0" + len(ana).to_bytes(4) + ana
    print("6. ", bytes(Frame(0, 1, 1, letter))[:14].hex(" "), "and then the message")


def seventh(house: House) -> None:
    """Numbers at the border of what one can write."""
    for number in ("1e1", "-0", "3.0000000000000001", "3.000001", "4e1", "41"):
        letter = f'{{"ring": "Costa", "floor": {number}}}'.encode()
        answer = house.ask("PUT /v1/things/5/delivery", letter).json()
        print(f"7.  {number:20} {answer.get('floor', answer.get('title'))}")


def heard(done: list[int], careful: bool) -> Iterator[int]:
    """Things are found at the same time, and they are ready in this order. What does he hear?"""
    ready, seen = set(), 0
    for number in done:
        ready.add(number)
        newest = max(ready)
        while careful and newest > 0 and not set(range(1, newest + 1)) <= ready:
            newest -= 1
        yield from sorted(n for n in ready if seen < n <= newest)
        seen = max(seen, newest)


def eighth() -> None:
    """Number 3 is ready before number 2."""
    order = [1, 3, 2, 4]
    print(
        f"8.  ready: {order}, heard with the largest number: {list(heard(order, False))}"
    )
    print(
        f"    heard with the largest number without a gap: {list(heard(order, True))}"
    )
    dice, missed = random.Random(64), 0
    for _ in range(1_000):
        order = sorted(range(1, 21), key=lambda n: n + dice.expovariate(0.5))
        assert (
            sorted(heard(order, True)) == list(heard(order, True)) == list(range(1, 21))
        )
        missed += 20 - len(list(heard(order, False)))
    print(
        f"    twenty things at the same time, 1,000 evenings: {missed:,} of 20,000 never heard"
    )


def tenth() -> None:
    """Who asks every five seconds, and who listens?"""
    asked = 283 * SECONDS // 5 * HOTELS
    breath = (
        9 * SECONDS // 15 * HOTELS
    )  # `:` and two empty rows, in a piece of their own
    print(f"10. asking: {asked / 1e9:.1f} GB a day", end="")
    print(
        f", listening: {(160 * 40 * HOTELS + breath) / 1e6:.0f} MB, and {breath / 1e6:.0f} of it are breath"
    )


def eleventh() -> None:
    """A queue for everybody who sleeps."""
    print(
        f"11. {HOTELS * 2_000 * 100 / 1e6:.0f} MB in the queues, and nothing with a bookmark"
    )


def twelfth() -> None:
    """The hotel waits for 300 ms, and the bank needs a second."""
    with opened("rust", bank=1_000) as slow, phone(slow) as lost:
        try:
            order = say.BringThingRequest(thing="5", ring="Reception")
            lost.BringThing(order, metadata=badge(), timeout=0.3)
        except grpc.RpcError as no:
            print("12.", why(no)[0], end="")
        for _ in range(2):
            ask = say.GetDeliveryRequest(thing="5")
            state = lost.GetDelivery(ask, metadata=badge()).delivery.state
            print(", then", say.State.Name(state), end="")
            sleep(1)
        print()


def fifteenth(house: House) -> None:
    """A program that is newer than our house also says a room."""
    answer = house.ask("PUT /v1/things/6/delivery", {"ring": "Costa", "room": "12"})
    print("15. JSON:", answer.status, answer.json()["errors"][0]["code"], end="")
    room = b"\x4a\x0212"  # number 9, a text with two signs
    order = say.BringThingRequest(thing="6", ring="Costa").SerializeToString() + room
    with phone(house) as lost:
        newer = say.BringThingRequest.FromString(order)
        said = lost.BringThing(newer, metadata=badge()).delivery
    print(f", gRPC: {say.State.Name(said.state)}, and nobody has read the room")


def main() -> None:
    third()
    with opened("rust", bank=5) as house:
        seventh(house)
        eighth()
        tenth()
        eleventh()
        twelfth()
        fifteenth(house)


if __name__ == "__main__":
    main()
