"""What a ride costs."""

AIRPORT_PRICE = 2000
BASE_PRICE = 325
PRICE_PER_KM = 95


def price_of(kind: str, km: int) -> int:
    return AIRPORT_PRICE if kind == "airport" else BASE_PRICE + PRICE_PER_KM * km
