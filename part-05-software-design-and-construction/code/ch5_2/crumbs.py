"""The same sum, cut into crumbs: no function has more than four lines. Is this better?"""

from invoice import (
    AIRPORT_PRICE,
    BASE_PRICE,
    CANCELLATION_FEE,
    DISCOUNT_PERCENT,
    FREE_SECONDS,
    NIGHT_EXTRA_PERCENT,
    PRICE_PER_KM,
    RIDES_FOR_DISCOUNT,
    Ride,
    is_night,
)


class TotalCalculator:
    def __init__(self, rides: list[Ride]) -> None:
        self.rides = rides
        self.cents = 0
        self.driven = 0

    def total(self) -> int:
        self.add_all_rides()
        self.subtract_discount_if_needed()
        return self.cents

    def add_all_rides(self) -> None:
        for self.ride in self.rides:
            self.add_ride()

    def add_ride(self) -> None:
        if self.ride.cancelled:
            self.add_cancelled_ride()
        else:
            self.add_driven_ride()

    def add_cancelled_ride(self) -> None:
        if self.is_too_late():
            self.add_fee()

    def is_too_late(self) -> bool:
        return self.ride.seconds > FREE_SECONDS

    def add_fee(self) -> None:
        self.price = self.fee()
        self.add_price()

    def fee(self) -> int:
        return CANCELLATION_FEE

    def add_driven_ride(self) -> None:
        self.driven += 1
        self.set_price()
        self.raise_price_at_night()
        self.add_price()

    def set_price(self) -> None:
        self.price = AIRPORT_PRICE if self.ride.to_airport else self.city_price()

    def city_price(self) -> int:
        return BASE_PRICE + PRICE_PER_KM * self.ride.km

    def raise_price_at_night(self) -> None:
        if is_night(self.ride.ordered_at):
            self.price = self.price * (100 + NIGHT_EXTRA_PERCENT) // 100

    def add_price(self) -> None:
        self.cents += self.price

    def subtract_discount_if_needed(self) -> None:
        if self.driven >= RIDES_FOR_DISCOUNT:
            self.subtract_discount()

    def subtract_discount(self) -> None:
        self.cents = self.cents * (100 - DISCOUNT_PERCENT) // 100
