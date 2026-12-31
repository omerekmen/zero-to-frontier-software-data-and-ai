"""Ten letters with which nobody may come in, and what happens if the house forgets one look.

python3.15 mistakes.py"""

import copy
from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256

from passkey import HAS_TRAVELLED, MAY_TRAVEL, House, Letter, No
from pocket import Browser, Phone

DOOR, NAME = "https://rides.example", "rides.example"


@dataclass
class Strange(Phone):
    """A phone that writes something else on its slip than what is true."""

    trick: Callable[[bytes], bytes] = bytes

    def slip(self, house: str, more: bytes = b"") -> bytes:
        return self.trick(super().slip(house, more))


class Scene:
    """Ana has a key in her phone, and a small one on her key ring, which cannot travel."""

    def __init__(self) -> None:
        self.house = House(NAME, DOOR)
        self.phone, self.ring = Strange(), Strange(travels=False, counts=True)
        for thing in (self.phone, self.ring):
            letter = Browser(thing).create(DOOR, NAME, "Ana", self.house.ask())
            self.house.welcome("Ana", letter)

    def letter(self, thing: Phone, door: str = DOOR, kind: str = "get") -> Letter:
        browser = Browser(thing)
        browser.belongs(door, NAME)
        note = browser.note(kind, door, self.house.ask())
        name, slip, seal = thing.sign(NAME, note)
        return Letter(name, note, slip, seal)


def marks(more: int = 0, less: int = 0) -> Callable[[bytes], bytes]:
    return lambda slip: slip[:32] + bytes([(slip[32] | more) & ~less]) + slip[33:]


def the_right_one(scene: Scene) -> Letter:
    return scene.letter(scene.phone)


def a_letter_for_a_new_key(scene: Scene) -> Letter:
    return scene.letter(scene.phone, kind="create")


def the_same_letter_again(scene: Scene) -> Letter:
    letter = scene.letter(scene.phone)
    scene.house.who(letter)
    return letter


def from_a_forgotten_page(scene: Scene) -> Letter:
    return scene.letter(scene.phone, door="https://blog.rides.example")


def a_key_of_another_house(scene: Scene) -> Letter:
    scene.phone.trick = lambda slip: sha256(b"hotel.example").digest() + slip[32:]
    return scene.letter(scene.phone)


def her_key_ring_in_the_street(scene: Scene) -> Letter:
    scene.ring.owner = lambda: (
        False
    )  # somebody touches it, but he does not know her number
    return scene.letter(scene.ring)


def a_slip_that_cannot_be(scene: Scene) -> Letter:
    scene.ring.trick = marks(more=HAS_TRAVELLED)
    return scene.letter(scene.ring)


def signed_with_his_own_key(scene: Scene) -> Letter:
    his, mine = Phone(), scene.letter(scene.phone)
    his.new_key(NAME, "somebody")
    _, slip, seal = his.sign(NAME, mine.browser)
    return Letter(mine.key, mine.browser, slip, seal)


def a_key_that_has_changed(scene: Scene) -> Letter:
    scene.ring.trick = marks(more=MAY_TRAVEL)
    return scene.letter(scene.ring)


def a_copy_of_her_key_ring(scene: Scene) -> Letter:
    thief = copy.deepcopy(scene.ring)
    scene.house.who(scene.letter(scene.ring))
    return scene.letter(thief)


def a_key_that_nobody_knows(scene: Scene) -> Letter:
    his = Phone()
    his.new_key(NAME, "somebody")
    return scene.letter(his)


LETTERS = (
    the_right_one,
    a_letter_for_a_new_key,
    the_same_letter_again,
    from_a_forgotten_page,
    a_key_of_another_house,
    her_key_ring_in_the_street,
    a_slip_that_cannot_be,
    signed_with_his_own_key,
    a_key_that_has_changed,
    a_copy_of_her_key_ring,
    a_key_that_nobody_knows,
)


def try_it(write: Callable[[Scene], Letter], forget: str = "") -> str:
    """What does the house say to this letter?"""
    scene = Scene()
    letter = write(scene)
    try:
        return f"come in, {scene.house.who(letter, forget)}"
    except No as why:
        return str(why)


def main() -> None:
    print(f"{'somebody shows':32}{'the house looks at':22}and if it forgets this look")
    for write in LETTERS:
        said = try_it(write)
        name = write.__name__.replace("_", " ")
        without = "" if said.startswith("come in") else try_it(write, said)
        print(f"{name:32}{said:22}{without}".rstrip())


if __name__ == "__main__":
    main()
