"""Every morning: which branches are open, and who will get into whose way?"""

from together import BEFORE, HOTELS, METRES
from workshop import Workshop


def fits(shop: Workshop, one: str, two: str) -> bool:
    """Would these two go together? Git tries it, and does not touch any file."""
    return shop.run("git", "merge-tree", "--write-tree", one, two).returncode == 0


def report(shop: Workshop) -> list[tuple[str, str, int, int, bool, list[str]]]:
    """Name, author, days, lines, whether it fits to main, and who is in its way."""
    names = shop.git("branch", "--format=%(refname:short)").split()
    branches = [name for name in names if name != "main"]
    now = int(shop.git("log", "-1", "--format=%ct", "main"))
    rows = []
    for name in branches:
        own = shop.git("log", "--reverse", "--format=%an %at", f"main..{name}")
        who, begun = own.splitlines()[0].split()
        stat = shop.git("diff", "--numstat", f"main...{name}").split()
        lines = sum(int(word) for word in stat if word.isdigit())
        others = [b for b in branches if b != name and not fits(shop, name, b)]
        days = round((now - int(begun)) / (24 * 60 * 60))
        rows.append((name, who, days, lines, fits(shop, name, "main"), others))
    return sorted(rows, key=lambda row: -row[2])


def three_weeks(shop: Workshop) -> None:
    """Four branches, each begun on another day, and a main line that moves on."""
    prices, bill = BEFORE["prices.py"], BEFORE["bill.py"]
    begun = (
        (1, "names", "Lena", {"bill.py": bill.replace("{guest}", "{guest.upper()}")}),
        (14, "metres", "Rui", METRES),
        (17, "hotels", "Fatma", HOTELS),
        (20, "tens", "Paula", {"prices.py": prices.replace("lometres)", "lometres, -1)")}),
    )  # fmt: skip
    shop.save("The price of a ride", BEFORE)
    for day, name, who, files in begun:
        shop.clock = 24 * day
        shop.git("switch", "-q", "-c", name, "main")
        shop.save(name, files, who=who)
    shop.clock = 24 * 21
    shop.git("switch", "-q", "main")
    shop.save("Write it out", {"bill.py": bill.replace("EUR", "euros")})


def main() -> None:
    with Workshop() as shop:
        three_weeks(shop)
        print("branch      by     days  lines  fits to main   in the way of")
        for name, who, days, lines, good, others in report(shop):
            print(
                f"{name:11} {who:6}{days:5}{lines:7}  {'yes' if good else 'no':14}"
                f" {', '.join(others) or '-'}"
            )


if __name__ == "__main__":
    main()
