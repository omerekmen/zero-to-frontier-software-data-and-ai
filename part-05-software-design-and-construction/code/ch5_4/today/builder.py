"""Builder. Free to change: what comes out of the same steps."""

PRICES = {"rye bread": 150, "cheese": 200, "tomato": 80}
SANDWICH = ["rye bread", "cheese", "tomato"]


def plate(parts: list[str]) -> str:
    return ", ".join(parts)


def bill(parts: list[str]) -> str:
    return f"{sum(PRICES[part] for part in parts) / 100:.2f} euros"


def show() -> list[str]:
    return [f"on the plate: {plate(SANDWICH)}", f"on the bill: {bill(SANDWICH)}"]
