"""The answers of the exercises 2, 6, 8, 9, 12 and 13."""

import hmac
import math
import secrets

import certificate

print("2. ", end="")
prime, start, ana, rides = 23, 5, 4, 3
from_ana, from_rides = start**ana % prime, start**rides % prime
print(f"Ana sends {from_ana}, and Rides sends {from_rides}.", end=" ")
print(f"Ana gets {from_rides**ana % prime}, and Rides gets {from_ana**rides % prime}")


def fits(pattern: str, name: str) -> bool:
    """Names have no large and small letters, so WWW.Rides.Example is the same as ours."""
    return certificate.fits(pattern.lower(), name.lower())


print("\n6. *.rides.example is good for    before   after")
for name in (
    "www.rides.example",
    "rides.example",
    "a.b.rides.example",
    "WWW.Rides.Example",
):
    before = certificate.fits("*.rides.example", name)
    print(f"   {name:28}{before!s:>8}{fits('*.rides.example', name)!s:>8}")

print("\n8. 120 ms there and back            trips   first byte")
for what, trips in (
    ("HTTP", 2),
    ("HTTPS with TLS 1.2", 4),
    ("HTTPS with TLS 1.3", 3),
    ("a known visitor who asks at once", 2),
    ("HTTP/3", 2),
    ("HTTP/3, a known visitor", 1),
):
    print(f"   {what:33}{trips:5}{trips * 120:10} ms")


def write_ticket(secret: bytes, visitor: str, until: int) -> str:
    text = f"{visitor}.{until}"
    return f"{text}.{hmac.digest(secret, text.encode(), 'sha256').hex()}"


def read_ticket(secret: bytes, ticket: str, now: int) -> str | None:
    """First the label, and then everything else."""
    text, _, seen = ticket.rpartition(".")
    expected = hmac.digest(secret, text.encode(), "sha256").hex()
    if not hmac.compare_digest(seen.encode(), expected.encode()):
        return None
    visitor, _, until = text.rpartition(".")
    return visitor if now < int(until) else None


print("\n9. ", end="")
secret = secrets.token_bytes(32)
ticket = write_ticket(secret, "visitor-17", 2_000)
print(ticket[:40] + "...")
for what, one, now in (
    ("in time", ticket, 1_000),
    ("too late", ticket, 3_000),
    ("another visitor", ticket.replace("17", "18"), 1_000),
    ("a longer time", ticket.replace(".2000.", ".9000."), 1_000),
    ("not even letters", "ü", 1_000),
):
    print(f"   {what:18}{read_ticket(secret, one, now)}")

print("\n12. ", end="")
letters = math.sqrt(2.0**97 * 2.0**-32)
days = letters / 10_000 / 86_400
print(
    f"{letters / 1e9:.1f} billion letters, after {days:.0f} days with 10,000 per second"
)

print("\n13. ", end="")
per_year = 300 * 365 / (45 * 2 / 3)
print(f"{per_year:,.0f} renewals per year, {per_year / 365:.0f} per day,", end=" ")
print(f"{per_year * 20 / 60 / 365:.1f} hours per day by hand")
