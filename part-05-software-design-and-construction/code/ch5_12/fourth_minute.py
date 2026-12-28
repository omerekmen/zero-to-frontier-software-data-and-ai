"""A change that looks harmless. Read it for a minute, and only then run it."""

START, PER_KILOMETRE = 250, 110  # cents
WAITING = 30  # cents for a minute, the first three minutes are free


def price(metres: int, waited: int = 0) -> int:
    fare = START + PER_KILOMETRE * metres // 1000
    if waited > 3:
        fare += WAITING * waited
    return fare


def repaired(metres: int, waited: int = 0) -> int:
    fare = START + PER_KILOMETRE * metres // 1000
    return fare + WAITING * max(0, waited - 3)


def main() -> None:
    assert price(2500) == 525
    assert price(2500, waited=10) == 825
    print("Selim's tests are green")
    print("minutes   Selim   after the question")
    for waited in (0, 2, 3, 4, 5, 10):
        first, then = price(2500, waited) / 100, repaired(2500, waited) / 100
        print(f"{waited:7}{first:8.2f}{then:21.2f}")


if __name__ == "__main__":
    main()
