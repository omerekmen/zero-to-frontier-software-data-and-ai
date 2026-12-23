"""Chapter 3.9, layer 3: hashed phone numbers are pseudonyms, not anonymity; a keyed hash holds."""

import hashlib
import hmac
import time

import numpy as np

rng = np.random.default_rng(4)
# Spanish mobile numbers have 9 digits and start with 6 or 7: 200 million possibilities
phones = [
    str(p)
    for p in rng.choice(np.arange(600_000_000, 800_000_000), 10_000, replace=False)
]
# The data owner's secret key; in practice secrets.token_bytes(32), kept in a key vault
key = rng.bytes(32)

plain = {hashlib.sha256(p.encode()).hexdigest() for p in phones}
keyed = {hmac.new(key, p.encode(), hashlib.sha256).hexdigest() for p in phones}
with open("data/phone_hashes.txt", "w") as f:
    f.write("\n".join(sorted(plain)) + "\n")
with open("data/phones.txt", "w") as f:  # the truth, to check the attack in Rust
    f.write("\n".join(sorted(phones)) + "\n")
print(f"1. {len(phones):,} riders published under SHA-256 of their phone number")
example = hashlib.sha256(phones[0].encode()).hexdigest()
print(f"   for example {phones[0]} -> {example[:24]}...")

# 2. The attacker tries every number from 600 000 000 to 600 999 999
t0 = time.perf_counter()
found = [
    n
    for n in range(600_000_000, 601_000_000)
    if hashlib.sha256(str(n).encode()).hexdigest() in plain
]
sec = time.perf_counter() - t0
expected = sum(p.startswith("600") for p in phones)
print("2. trying all 1,000,000 numbers that start with 600:")
print(f"   {sec:.2f} s, {1 / sec:.1f} million hashes per second")
print(f"   pseudonyms reversed: {len(found)} of the {expected} that start with 600")
minutes = 200 * sec / 60
print(f"   all 200 million numbers at this speed: {minutes:.1f} minutes on one core")

# 3. The same attack against a keyed hash, without the key
found_keyed = [
    n
    for n in range(600_000_000, 601_000_000)
    if hashlib.sha256(str(n).encode()).hexdigest() in keyed
]
print(f"3. against HMAC-SHA-256 with a secret key: {len(found_keyed)} reversed")
same = hmac.new(key, phones[0].encode(), hashlib.sha256).hexdigest()
print(f"   the owner still gets the same pseudonym every time: {same[:24]}...")
