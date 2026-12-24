"""Seven passports, and only one of them is good. What does a browser look at?"""

from datetime import UTC, datetime, timedelta

from certificate import Certificate, complaint, write
from offices import Papers

now = datetime.now(UTC)
rides, stranger = (
    Papers.new("rides.example"),
    Papers.new("rides.example", office="Strange"),
)
museum = Papers.new("museum.test")
shop = Papers.new("shop.test")
passport, office = rides.chain

# The shop has a good passport, and uses it to sign one for somebody else.
forged = write(
    *("rides.example", stranger.public, "shop.test", shop.public, shop.secret),
    *(now - timedelta(days=1), now + timedelta(days=30), ("rides.example",)),
)
changed = bytearray(passport.whole)
changed[changed.index(b"rides.example")] ^= 1
cases: list[tuple[str, list[Certificate], list[Certificate], int]] = [
    ("the right one", rides.chain, [rides.root], 0),
    ("the same, 100 days later", rides.chain, [rides.root], 100),
    ("of somebody else", museum.chain, [museum.root], 0),
    ("the office in the middle is missing", [passport], [rides.root], 0),
    ("signed by an unknown office", stranger.chain, [rides.root], 0),
    ("signed by a shop", [forged, *shop.chain], [shop.root], 0),
    ("one letter changed", [Certificate.read(bytes(changed)), office], [rides.root], 0),
]
for what, chain, known, later in cases:
    result = complaint(chain, "rides.example", known, now + timedelta(days=later))
    print(f"{what:37}{result or 'welcome'}")
