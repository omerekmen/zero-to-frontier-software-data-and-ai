"""The cashier and the wallet: who may know what is in it?"""

from dataclasses import dataclass, field


@dataclass
class Wallet:
    cents: int
    vouchers: list[int] = field(default_factory=list)


@dataclass
class Guest:
    wallet: Wallet

    def pay(self, cents: int) -> bool:
        """Vouchers first, then cash. Nobody else has to know this."""
        rest = max(0, cents - sum(self.wallet.vouchers))
        if self.wallet.cents < rest:
            return False
        self.wallet.vouchers.clear()
        self.wallet.cents -= rest
        return True


@dataclass
class Ride:
    guest: Guest
    price: int


def reach_into_the_pocket(ride: Ride) -> bool:
    if ride.guest.wallet.cents < ride.price:
        return False
    ride.guest.wallet.cents -= ride.price
    return True


def ask_the_guest(ride: Ride) -> bool:
    return ride.guest.pay(ride.price)


if __name__ == "__main__":
    for cashier in (reach_into_the_pocket, ask_the_guest):
        ride = Ride(Guest(Wallet(cents=300, vouchers=[1000])), price=990)
        print(f"{cashier.__name__:22} paid: {cashier(ride)}")
