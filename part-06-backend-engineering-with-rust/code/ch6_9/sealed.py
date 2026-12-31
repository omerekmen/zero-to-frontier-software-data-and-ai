"""A letter with a seal, by hand (JSON Web Token, RFC 7519), and what careless readers make of it.

python3.15 sealed.py

Everybody can read such a letter, and only the one with the key can write it. So a house can
check it without asking anybody. This is the whole idea, and also the danger: the reader has to
look at everything himself."""

import copy
import hmac
import json
from collections.abc import Callable
from typing import Any

from passkey import No, Point, data, is_right, text
from pocket import new_key, sign

type Seal = Callable[[bytes], bytes]
type Claims = dict[str, Any]

RIDES, HARBOUR, LAKE = "https://rides.example", "hotel-harbour", "hotel-lake"
KIND = "rides-door+jwt"  # it opens our door, and is good for nothing else
NOW = 1_798_822_800  # January 1, 2027, at 17:00 in Greenwich


def write(says: Claims, seal: Seal, **head: Any) -> str:
    """Head, words and seal, with two dots between them (RFC 7515)."""
    both = [json.dumps(part, separators=(",", ":")).encode() for part in (head, says)]
    front = ".".join(map(text, both))
    return f"{front}.{text(seal(front.encode()))}"


def parts(front: str) -> list[dict[str, Any]]:
    """Head and words. This needs no key, and so it proves nothing."""
    return [json.loads(data(part)) for part in front.split(".")]


def with_a_pair(secret: int) -> Seal:
    """ES256. The house knows only the public half, so it can check the seal, and not make one."""

    def seal(words: bytes) -> bytes:
        r, s = sign(secret, words)
        return r.to_bytes(32) + s.to_bytes(32)

    return seal


def with_a_password(secret: bytes) -> Seal:
    """HS256. Whoever can check this seal can also make it."""
    return lambda words: hmac.digest(secret, words, "sha256")


def as_text(point: Point) -> bytes:
    """A public key as everybody can find it on the web site of its owner."""
    return f"{point[0]:064x}{point[1]:064x}".encode()


def fits(kind: str, key: Point, words: bytes, seal: bytes) -> bool:
    match kind:
        case "ES256" if len(seal) == 64:
            both = int.from_bytes(seal[:32]), int.from_bytes(seal[32:])
            return is_right(key, words, both)
        case "HS256":
            return hmac.compare_digest(with_a_password(as_text(key))(words), seal)
        case "none":
            return seal == b""
    return False


class Reader:
    """The door of Rides. It knows its hotels, and the public key of each one."""

    def __init__(self, keys: dict[str, tuple[str, Point]]) -> None:
        self.keys = keys  # the name of the key, its owner, the key
        self.seen: set[str] = set()

    def read(self, letter: str, now: float = NOW, forget: str = "") -> str:
        """Who is it? `forget` leaves one look out, only to show what happens then."""
        front, _, seal = letter.rpartition(".")
        head, says = parts(front)
        owner, key = self.keys.get(str(head.get("kid")), ("", None))
        if key is None and forget == "the key":
            owner, key = says["iss"], tuple(head["jwk"])  # he has brought it along!
        looks = {"the key": key is not None}
        if key is not None:
            kind = head["alg"] if forget == "the kind of seal" else "ES256"
            looks |= {
                "the kind of seal": head["alg"] == "ES256",
                "the seal": fits(kind, key, front.encode(), data(seal)),
                "the writer": says["iss"] == owner,
                "the reader": says["aud"] == RIDES,
                "the clock": now < says["exp"] <= now + 300,
                "the kind of letter": head.get("typ") == KIND,
                "only once": says["jti"] not in self.seen,
            }
        for look, fine in looks.items():
            if not fine and look != forget:
                raise No(look)
        self.seen.add(says["jti"])
        return str(says["iss"])


class Scene:
    """Two hotels, and a thief with a pair of his own."""

    def __init__(self, now: int = NOW) -> None:
        self.now = now
        self.harbour, public = new_key()
        self.lake, other = new_key()
        self.thief, self.his = new_key()
        self.public = public
        self.door = Reader({"h1": (HARBOUR, public), "l1": (LAKE, other)})

    def says(self, **other: Any) -> Claims:
        return {
            "iss": HARBOUR,
            "aud": RIDES,
            "exp": self.now + 60,
            "jti": "7Qm2",
        } | other

    def letter(self, **other: Any) -> str:
        seal = with_a_pair(self.harbour)
        return write(self.says(**other), seal, alg="ES256", kid="h1", typ=KIND)

    def by(self, seal: Seal, alg: str, kid: str, **head: Any) -> str:
        return write(self.says(), seal, alg=alg, kid=kid, typ=KIND, **head)


def the_right_one(scene: Scene) -> str:
    return scene.letter()


def without_any_seal(scene: Scene) -> str:
    return scene.by(lambda _: b"", "none", "h1")


def sealed_with_our_public_key(scene: Scene) -> str:
    return scene.by(with_a_password(as_text(scene.public)), "HS256", "h1")


def with_his_own_key_in_it(scene: Scene) -> str:
    return scene.by(with_a_pair(scene.thief), "ES256", "x9", jwk=scene.his)


def with_other_words(scene: Scene) -> str:
    """The Lake has written an honest letter. Then somebody has changed the name in it."""
    honest = write(
        scene.says(iss=LAKE), with_a_pair(scene.lake), alg="ES256", kid="h1", typ=KIND
    )
    head, _, seal = honest.split(".")
    return f"{head}.{text(json.dumps(scene.says()).encode())}.{seal}"


def from_the_other_hotel(scene: Scene) -> str:
    """The Lake has a good key. It writes that it is the Harbour."""
    return scene.by(with_a_pair(scene.lake), "ES256", "l1")


def for_another_house(scene: Scene) -> str:
    return scene.letter(aud="https://flowers.example")


def from_last_month(scene: Scene) -> str:
    return scene.letter(exp=scene.now - 30 * 86_400)


def a_letter_of_another_kind(scene: Scene) -> str:
    """The Harbour has signed it, but as a receipt."""
    seal = with_a_pair(scene.harbour)
    return write(scene.says(), seal, alg="ES256", kid="h1", typ="receipt+jwt")


def the_same_letter_again(scene: Scene) -> str:
    scene.door.read(letter := scene.letter())
    return letter


LETTERS: list[Callable[[Scene], str]] = [
    the_right_one,
    without_any_seal,
    sealed_with_our_public_key,
    with_his_own_key_in_it,
    with_other_words,
    from_the_other_hotel,
    for_another_house,
    from_last_month,
    a_letter_of_another_kind,
    the_same_letter_again,
]


def answer(door: Reader, letter: str, forget: str = "") -> str:
    try:
        return f"come in, {copy.deepcopy(door).read(letter, forget=forget)}"
    except No as why:
        return str(why)


def main() -> None:
    scene = Scene()
    letter = the_right_one(scene)
    print("Everybody can read it:\n")
    for part, name in zip(letter.split("."), ("head", "words", "seal"), strict=True):
        shown = f"{len(data(part))} bytes" if name == "seal" else data(part).decode()
        print(f"{name:6} {part[:24]:24}... {shown}")
    print(f"\n{len(letter)} letters in all\n")
    print(f"{'somebody shows':30}{'the house looks at':22}and if it forgets this look")
    for one in LETTERS:
        scene = Scene()
        letter = one(scene)
        why = answer(scene.door, letter)
        then = "" if one is the_right_one else answer(scene.door, letter, why)
        print(f"{one.__name__.replace('_', ' '):30}{why:22}{then}".rstrip())


if __name__ == "__main__":
    main()
