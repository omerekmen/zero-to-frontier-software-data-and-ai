"""What does a guest pay who cancels a ride?"""

FREE_SECONDS = 300
LATE_MINUTES = 10
FEE = 400


def fee(seconds: int, late: int) -> int:
    """Seconds since the order, and how many minutes the driver is late."""
    if seconds <= FREE_SECONDS or late > LATE_MINUTES:
        return 0
    return FEE
