"""A door in front of the main line. Nobody comes in who does not fit to those inside."""

from together import HOTELS, three_branches
from workshop import Workshop


def knock(shop: Workshop, branch: str) -> str:
    """Try the change together with everything that is inside. Then main may move."""
    shop.git("switch", "-q", "--detach", "main")
    if shop.run("git", "merge", "-q", "--no-edit", branch).returncode:
        shop.git("merge", "--abort")
        return "stays outside, it does not fit any more"
    green, words = shop.tests()
    if not green:
        return f"stays outside: {words}"
    shop.git("branch", "-f", "main", "HEAD")
    return "is in"


def main() -> None:
    with Workshop() as shop:
        three_branches(shop)
        for branch in ("metres", "hotels"):
            print(f"{branch:8} {knock(shop, branch)}")

        # Fatma takes over what has changed, and repairs her part
        shop.git("switch", "-q", "hotels")
        shop.git("merge", "-q", "--no-edit", "main", who="Fatma")
        in_metres = {
            name: text.replace("[float]", "[int]")
            .replace("kilometres", "metres")
            .replace("[2.5, 10.0]", "[2500, 10_000]")
            for name, text in HOTELS.items()
        }
        shop.save("The hotels count in metres, too", in_metres, who="Fatma")
        print(f"hotels   {knock(shop, 'hotels')}")
        shop.git("switch", "-q", "main")
        print(f"main     {shop.tests()[1]}")


if __name__ == "__main__":
    main()
