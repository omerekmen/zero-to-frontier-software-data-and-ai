"""Chapter 3.6, layer 4: a split that stays put as the data grows, by hashing a key."""

import numpy as np
from sklearn.model_selection import train_test_split  # type: ignore[import-untyped]
from sklearn.utils import murmurhash3_32  # type: ignore[import-untyped]

SEED, TEST_PER_10000 = 36, 2000  # 20% of keys go to the test set


def in_test(key: str) -> bool:
    """The same key always lands on the same side, whatever else is in the data."""
    return murmurhash3_32(key, seed=SEED, positive=True) % 10_000 < TEST_PER_10000


# 1. A random split, redone after 10% more rows arrive
old = np.arange(1_000_000)
new = np.arange(1_100_000)
_, test_old = train_test_split(old, test_size=0.2, random_state=0)
_, test_new = train_test_split(new, test_size=0.2, random_state=0)
was, now = np.isin(old, test_old), np.isin(old, test_new)
moved = (was != now).mean()
print(
    f"1. random split, 1,000,000 rows then 1,100,000: {moved:.1%} of the old rows changed side"
)
print(f"   old test rows now in training: {(was & ~now).sum():,}")

# 2. A hash split of the same keys, computed before and after the new rows arrive
before = np.array([in_test(str(k)) for k in old])
flags = np.array([in_test(str(k)) for k in new])
print(f"2. hash split: test share {before.mean():.2%} of the first million keys,")
print(
    f"   {flags.mean():.2%} of all 1,100,000; old rows that changed side:"
    f" {(before != flags[:1_000_000]).sum()}"
)

# 3. Hashing the group key keeps each group on one side
rider = new // 25  # 25 rides per rider, as in layer 3
by_ride = flags.reshape(-1, 25)
by_rider = np.array([in_test(f"rider-{r}") for r in np.unique(rider)])
split_riders = (by_ride.any(axis=1) & ~by_ride.all(axis=1)).mean()
print(f"3. hashing ride ids: {split_riders:.1%} of riders have rides on both sides")
print(f"   hashing rider ids: 0% by construction; riders in test {by_rider.mean():.1%}")

# 4. The first keys, for the cross-check against the Rust crate
first = [k for k in range(20) if in_test(str(k))]
print(f"4. test keys among 0-19: {first}")
