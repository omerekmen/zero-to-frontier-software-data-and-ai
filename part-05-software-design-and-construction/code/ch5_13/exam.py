"""Which tests does the helper need, until it writes the right program?"""

from helper import MINUTES, RIGHT, Values, passing, programs, right


def mistake(values: Values) -> str:
    """The first minute at which it goes wrong, in words."""
    for minutes in MINUTES:
        if values[minutes] != RIGHT[minutes]:
            return f"for m = {minutes}, it says {values[minutes]}, and not {RIGHT[minutes]}"
    return "nothing, it is right"


def main() -> None:
    print(f"It knows {len(programs()):,} programs with at most five pieces.\n")
    tests: dict[int, int] = {}
    for minutes in (10, 0, 3, 4):
        tests[minutes] = right(minutes)
        green = passing(tests)
        values, text = green[0]
        print(f"One more test: {minutes} minutes cost {tests[minutes]} cents")
        print(f"   {len(green)} programs are green. The shortest one: {text}")
        print(f"   What is wrong with it: {mistake(values)}\n")
    print("And with two tests that somebody has chosen well, 4 and 2 minutes:")
    green = passing({minutes: right(minutes) for minutes in (4, 2)})
    print(f"   {len(green)} programs are green. The shortest one: {green[0][1]}")
    print("With 10 and 2 minutes:")
    green = passing({minutes: right(minutes) for minutes in (10, 2)})
    print(f"   {len(green)} programs are green. The shortest one: {green[0][1]}")


if __name__ == "__main__":
    main()
