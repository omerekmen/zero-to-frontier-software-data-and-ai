"""The rule of fee.py with a small mistake: at exactly 300 seconds, the guest pays."""

from fee import FEE, FREE_SECONDS, LATE_MINUTES


def fee(seconds: int, late: int) -> int:
    if seconds < FREE_SECONDS or late > LATE_MINUTES:
        return 0
    return FEE
