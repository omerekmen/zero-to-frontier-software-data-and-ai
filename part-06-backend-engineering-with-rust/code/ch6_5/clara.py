"""Clara's first idea: one long list, and everything stands in it. Then we take it apart by hand.

A rule like `ride -> guest` says: whoever knows the ride also knows the guest.
"""

from itertools import combinations

type Names = frozenset[str]
type Rules = list[tuple[Names, Names]]
type Row = dict[str, object]


def names(text: str) -> Names:
    """`names("ride guest")` is shorter than a set with quotation marks."""
    return frozenset(text.split())


LIST: list[Row] = [
    dict(
        zip(
            ("thing", "what", "ride", "guest", "metres", "courier", "phone"),
            row,
            strict=True,
        )
    )
    for row in [
        (3, "black umbrella", 7, "ana-17", 2_000, "Rui", "...01"),
        (5, "grey hat", 21, "hotel-harbour", 3_000, "Rui", "...01"),
        (6, "blue scarf", 22, "hotel-harbour", 3_000, "Inês", "...02"),
        (7, "yellow umbrella", 21, "hotel-harbour", 3_000, "Rui", "...01"),
        (13, "teddy bear", 21, "hotel-harbour", 3_000, "Inês", "...02"),
    ]
]
EVERYTHING = frozenset(LIST[0])
RULES: Rules = [
    (names("thing"), names("what ride courier")),
    (names("ride"), names("guest")),
    (names("guest"), names("metres")),
    (names("courier"), names("phone")),
]


def closure(known: Names, rules: Rules) -> Names:
    """If somebody knows this, what does he know in the end?"""
    for left, right in rules:
        if left <= known and not right <= known:
            return closure(known | right, rules)
    return known


def keys(everything: Names, rules: Rules) -> list[Names]:
    """The smallest sets of names from which everything else follows."""
    found: list[Names] = []
    for size in range(1, len(everything) + 1):
        for some in map(frozenset, combinations(sorted(everything), size)):
            if everything <= closure(some, rules) and not any(
                key <= some for key in found
            ):
                found.append(some)
    return found


def split(table: Names, rules: Rules) -> list[Names]:
    """As long as a rule begins with something that is no key, its facts get a table of their own."""
    for size in range(1, len(table)):
        for left in map(frozenset, combinations(sorted(table), size)):
            knows = closure(left, rules) & table
            if left < knows < table:
                return split(knows, rules) + split(left | (table - knows), rules)
    return [table]


def only(rows: list[Row], wanted: Names) -> list[Row]:
    """These columns, and every row only once."""
    unique = {tuple((name, row[name]) for name in sorted(wanted)) for row in rows}
    return [dict(row) for row in sorted(unique, key=str)]


def join(left: list[Row], right: list[Row]) -> list[Row]:
    """All pairs that say the same wherever both of them say something."""
    return [
        one | other
        for one in left
        for other in right
        if all(one[name] == other[name] for name in one.keys() & other.keys())
    ]


def together(parts: list[Names]) -> list[Row]:
    """Takes the list apart, and puts it together again."""
    whole = only(LIST, parts[0])
    for part in parts[1:]:
        whole = join(whole, only(LIST, part))
    return only(whole, EVERYTHING)


def words(some: Names) -> str:
    """In the order of the list."""
    return " ".join(name for name in LIST[0] if name in some)


if __name__ == "__main__":
    for start in ("ride", "courier", "thing"):
        print(f"who knows the {start:<8} knows: {words(closure(names(start), RULES))}")
    print("key:", *map(words, keys(EVERYTHING, RULES)))

    tables = split(EVERYTHING, RULES)
    print("\nthe tables:")
    for table in tables:
        print(f"    {words(table):<28} {len(only(LIST, table))} rows")
    back = together(tables)
    print(
        f"put together again: {len(back)} rows, the same: {back == only(LIST, EVERYTHING)}"
    )

    wrong = [names("thing what ride guest metres"), names("guest courier phone")]
    back = together(wrong)
    invented = [row for row in back if row not in LIST]
    print(
        f"\ntaken apart at the wrong place: {len(back)} rows, {len(invented)} are invented"
    )
    print("    for example:", *(f"{invented[0][name]}" for name in ("what", "courier")))

    print("\nRui gets a new phone:")
    print(
        "    in the long list:",
        sum(row["courier"] == "Rui" for row in LIST),
        "rows change",
    )
    phones = only(LIST, names("courier phone"))
    print(
        "    in the table of the couriers:",
        sum(row["courier"] == "Rui" for row in phones),
    )
