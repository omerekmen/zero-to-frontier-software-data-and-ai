"""Whose address is it? Everybody can write into X-Forwarded-For, also the visitor."""

import collections
from collections.abc import Callable

OURS = {"10.0.0.5", "10.0.0.7"}  # our own servers, which stand in front of the app
MOST = 5  # so many questions may come from one address


def careless(forwarded: str, neighbour: str) -> str:
    """Believes the first address of the list."""
    return forwarded.split(",")[0].strip() or neighbour


def careful(forwarded: str, neighbour: str) -> str:
    """Goes back from the end, as long as one of our own servers has written it down."""
    way = [address.strip() for address in forwarded.split(",") if address.strip()]
    for address in reversed([*way, neighbour]):
        if address not in OURS:
            return address
    return neighbour


def let_in(find: Callable[[str, str], str], questions: list[tuple[str, str]]) -> int:
    """How many questions pass, if every address may ask only a few times?"""
    seen: collections.Counter[str] = collections.Counter()
    for forwarded, neighbour in questions:
        seen[find(forwarded, neighbour)] += 1
    return sum(min(number, MOST) for number in seen.values())


if __name__ == "__main__":
    # One visitor, who claims to be somebody else each time. Our server in front has
    # added the address from which the question has really come.
    questions = [
        (f"198.51.100.{number}, 203.0.113.9", "10.0.0.5") for number in range(200)
    ]
    for find in careless, careful:
        address = find(*questions[0])
        passed = let_in(find, questions)
        print(f"{find.__name__:9} {address:13} {passed:4} of {len(questions)} get in")
    print("without a server in front:", careful("", "192.0.2.77"))
    print("behind two of them:       ", careful("192.0.2.77, 10.0.0.7", "10.0.0.5"))
