"""What the state gets."""

TAX_PERCENT = 6


def tax_in(price: int) -> int:
    """How much of a price is tax?"""
    return price - round(price * 100 / (100 + TAX_PERCENT))
