"""Data that stand in the same strict rule must be guarded together. Which islands does this give?"""

from collections.abc import Iterable

# Every rule with the data that it speaks about
RULES: dict[str, set[str]] = {
    "there are never more guests than seats": {"guests", "seats"},
    "every stop belongs to a guest": {"guests", "stops"},
    "the parts of a bill add up to its amount": {"amount", "parts"},
    "nobody pays the same part twice": {"parts", "payments"},
    "a request has at most one driver": {"request"},
    "ten trips on a day bring 5 euros": {"trips today", "bonus"},
    "trips today counts the trips of a driver": {"trips today", "guests"},
    "the number on Maya's screen counts all payments": {"screen", "payments"},
    "and all trips": {"screen", "guests"},
}
LATE = {  # it is enough if these are true a little later
    "trips today counts the trips of a driver",
    "the number on Maya's screen counts all payments",
    "and all trips",
}


def islands(rules: Iterable[set[str]]) -> list[set[str]]:
    """Two pieces of data are on the same island if a chain of rules leads from one to the other."""
    found: list[set[str]] = []
    for rule in rules:
        touched = [island for island in found if island & rule]
        found = [island for island in found if not island & rule]
        found.append(rule.union(*touched))
    return sorted(found, key=lambda island: (-len(island), sorted(island)))


def main() -> None:
    print("if all rules are strict:")
    for island in islands(RULES.values()):
        print("  " + ", ".join(sorted(island)))
    strict = [data for rule, data in RULES.items() if rule not in LATE]
    print("if three of them may be late:")
    for island in islands(strict):
        print("  " + ", ".join(sorted(island)))


if __name__ == "__main__":
    main()
