"""What becomes of a function that wants to please everybody."""

from itertools import product

from parts.tax import tax_in


def letter(
    cents: int, *, driver: bool = False, museum: bool = False, sms: bool = False
) -> str:
    """Once, this was only the receipt."""
    word = "Your share" if driver else "Together" if museum else "Your ride"
    text = f"{word}: {cents / 100:.2f} euros"
    if not driver:
        text += f", {tax_in(cents) / 100:.2f} of it tax"
    if sms and not museum:
        text = text[:160]
    return text + "."


if __name__ == "__main__":
    ways = product((False, True), repeat=3)
    letters = {letter(990, driver=d, museum=m, sms=s) for d, m, s in ways}
    print(f"{2**3} ways to call it, {len(letters)} different letters")
