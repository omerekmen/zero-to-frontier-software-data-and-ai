"""Flyweight. Free to change: how many things share the same heavy part."""


class Recipe:
    """The heavy part: a whole page of text."""

    def __init__(self, number: int) -> None:
        self.text = f"number {number}: " + "first cut the onions, " * 50


class Menu:
    def __init__(self) -> None:
        self.recipes: dict[int, Recipe] = {}

    def get(self, number: int) -> Recipe:
        if number not in self.recipes:
            self.recipes[number] = Recipe(number)
        return self.recipes[number]


class Slip:
    """The light part: a table, and a hint where the recipe is."""

    def __init__(self, table: int, recipe: Recipe) -> None:
        self.table = table
        self.recipe = recipe


def show() -> list[str]:
    menu = Menu()
    slips = [Slip(table, menu.get(14 if table % 2 else 7)) for table in range(100)]
    recipes = {id(slip.recipe) for slip in slips}
    return [f"{len(slips)} slips, and {len(recipes)} recipes"]
