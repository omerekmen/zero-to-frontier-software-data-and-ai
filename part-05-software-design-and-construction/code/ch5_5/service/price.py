"""What a ride costs, in cents."""


def price(km: int, hour: int) -> int:
    cents = 325 + 95 * km
    if hour >= 22 or hour < 6:
        cents = cents * 125 // 100
    return cents
