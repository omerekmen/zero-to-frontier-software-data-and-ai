"""A ride is over, and three colleagues want to know."""

from week.bell import Bell, Ride

owed: dict[str, int] = {}
rides_today: list[int] = []


def send_receipt(ride: Ride) -> None:
    print(f"  to {ride.guest}: {ride.cents / 100:.2f} euros, thank you")


def pay_driver(ride: Ride) -> None:
    owed[ride.driver] = owed.get(ride.driver, 0) + ride.cents * 80 // 100


def count_for_the_city(ride: Ride) -> None:
    rides_today.append(ride.number)


if __name__ == "__main__":
    finished = Bell()
    finished.listeners.append(send_receipt)
    finished.listeners.append(pay_driver)
    finished.listeners.append(count_for_the_city)

    finished.ring(Ride(1, "ana", "ben", 1060))
    finished.ring(Ride(2, "museum", "ben", 2120))
    print(f"owed to the drivers: {owed}")
    print(f"rides for the city:  {rides_today}")
