"""Two wishes for the same line. Git does not decide, it asks."""

from workshop import Workshop

BEFORE = """\
START = 250
WAITING = 30
PER_KILOMETRE = 110
LUGGAGE = 100
NIGHT = 200
"""
LENA = {"PER_KILOMETRE = 110": "PER_KILOMETRE = 120", "NIGHT = 200": "NIGHT = 250"}
SELIM = {"START = 250": "START = 300", "NIGHT = 200": "NIGHT = 300"}


def changed(wishes: dict[str, str], text: str = BEFORE) -> str:
    for old, new in wishes.items():
        text = text.replace(old, new)
    return text


def main() -> None:
    with Workshop() as shop:
        shop.save("Five prices", {"list.py": BEFORE})
        shop.git("switch", "-q", "-c", "selim")
        shop.save("The start costs more", {"list.py": changed(SELIM)}, who="Selim")
        shop.git("switch", "-q", "main")
        shop.save("Fuel costs more", {"list.py": changed(LENA)}, who="Lena")
        said = shop.run("git", "merge", "selim")
        print(said.stdout)
        print((shop.folder / "list.py").read_text(), end="")


if __name__ == "__main__":
    main()
