"""Pay by the month, or by the request? With prices of December 2026, in dollars."""

SERVER = 6.00  # a small virtual machine for one month, always on
PER_REQUEST = 0.20 / 1_000_000
PER_GB_SECOND = 0.0000166667
FREE_REQUESTS, FREE_GB_SECONDS = 1_000_000, 400_000  # every month
MEMORY, SECONDS = 0.25, 0.1  # one request needs 256 MB for a tenth of a second


def by_request(requests: float) -> float:
    """The price of one month with so many requests."""
    gb_seconds = requests * MEMORY * SECONDS
    return (
        max(0.0, requests - FREE_REQUESTS) * PER_REQUEST
        + max(0.0, gb_seconds - FREE_GB_SECONDS) * PER_GB_SECOND
    )


for a_day in (1_000, 100_000, 1_000_000, 10_000_000):
    price = by_request(30 * a_day)
    print(f"{a_day:12,} requests a day: {price:7.2f} dollars a month")

low, high = 0.0, 1e9
while high - low > 1000:
    middle = (low + high) / 2
    low, high = (middle, high) if by_request(middle) < SERVER else (low, middle)
each_second = low / 30 / 86400
print(
    f"the same price as the server: {low / 30:,.0f} a day, or {each_second:.0f} a second"
)
