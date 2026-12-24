"""One till for everybody, and two tests that are right on their own."""

from collections.abc import Callable
from itertools import permutations

from classic.singleton import Till

type Test = Callable[[], None]


def test_a_guest_pays() -> None:
    Till.instance().take(500)
    assert Till.instance().cents == 500


def test_a_new_day_begins_with_nothing() -> None:
    assert Till.instance().cents == 0


def new_program() -> None:
    """What happens when Python starts again."""
    Till._only = None


def run(tests: tuple[Test, ...]) -> str:
    new_program()
    results = []
    for test in tests:
        try:
            test()
        except AssertionError:
            results.append(f"{test.__name__} FAILS")
        else:
            results.append(f"{test.__name__} passes")
    return ", ".join(results)


if __name__ == "__main__":
    tests = (test_a_guest_pays, test_a_new_day_begins_with_nothing)
    print("each one alone:")
    for test in tests:
        print(" ", run((test,)))
    print("together:")
    for order in permutations(tests):
        print(" ", run(order))
