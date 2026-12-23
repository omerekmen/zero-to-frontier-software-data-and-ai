# 3.9 Data responsibility

[Contents](../README.md) · [Part III](README.md) · [← 3.8 Data at scale](08-data-at-scale.md) · [Code](code/)

Every dataset in this part is about people: riders, their trips, their ratings, their comments. Data about people raises questions that clean code does not answer on its own. Who is in the data, who is missing, and does it matter? Can a person be recognized in data that has no names? What may the data be used for, by whom, and for how long? What happens when someone asks to be forgotten? Laws such as the European Union's General Data Protection Regulation (GDPR) and AI Act turn some of these questions into duties. The habits come first, though: they decide whether a project respects the people it is about, and whether its results can be trusted.

This chapter measures each question on the rides and on simulated populations. The first two layers are for everyone: who answers a survey decides what it says, and a few ordinary facts are enough to single a person out. The next three show why replacing names with hashes is not anonymization, how differential privacy gives a guarantee that survives clever questions, and what it takes to delete a person from a table, its history and a model. The last shows that a trained model can betray its training data, and gathers the rules that a responsible data programme lives by: consent, licences, the law, and fair treatment of the people who label data. The chapter explains ideas and points to the texts that matter; it is not legal advice.

## Level map

| Layer | Level | Read it if |
| --- | --- | --- |
| Who is in the data | L1 | You collect data through surveys, apps or sign-ups, or analyse data that someone else collected |
| What makes data personal | L1 | You handle any data about people, even without names |
| Pseudonyms are not anonymity | L2 | You are asked to "anonymize" a dataset before it is shared |
| Differential privacy | L3 | You publish statistics about people or answer questions about them |
| Deleting data | L4 | You run systems that must honour requests to delete personal data |
| Models remember, and the rules around data | L5 | You decide what data an organization may collect, keep, share and train on |

An L1 reader can stop after the second layer, the summary and the L1 exercises.

## Prerequisites

The first two layers need only data frames, group counts and joins (chapters [3.2](02-getting-and-storing-data.md) to [3.4](04-exploratory-data-analysis.md)). The third uses hash functions (chapter [3.6](06-splitting-and-validation.md)) and some Rust. The fourth uses probability distributions from Part I and introduces the Laplace distribution it needs. The fifth reuses the table format of chapter [3.8](08-data-at-scale.md), and the last uses classifiers and ROC AUC (chapters [3.5](05-feature-engineering.md) to [3.7](07-labeling-and-annotation.md)).

The programs were run with Python 3.15.2, Polars 2.2.0, NumPy 2.5.5 and scikit-learn 1.10.0, and with Rust 1.100.1 and no external crates. The machine was a Linux machine with 2 cores. The Python programs run from the python folder after make\_rides.py. ch3\_9\_deletion.py imports the table format in ch3\_8\_table.py, and the Rust program reads the hashes that ch3\_9\_pseudonyms.py writes.

## [L1] Who is in the data

Data describes the people who ended up in it, and they are rarely a random draw from the people a question is about. Two kinds of bias matter most:

- **Sampling bias.** Some people are more likely to be included than others: a survey run through a partner in one city, an app that only some customers use, sensors that cover some neighbourhoods better than others.
- **Non-response bias.** People who are asked decide whether to answer, and their decision is related to the answer: unhappy customers write reviews, enthusiasts fill in surveys.

Both can make a dataset of any size wrong. In 1936 the magazine Literary Digest mailed 10 million ballots and got about 2.4 million back. It predicted that Alf Landon would beat Franklin Roosevelt, who then won with about 61% of the vote, and historians attribute much of the error to who chose to answer.

The program gives each of the million rides a true satisfaction from 1 to 5 stars, which is known here and never in practice. It then estimates the average satisfaction three ways: from a random sample; from a sample in which Madrid riders are five times as likely to be asked; and by asking everyone and letting them choose whether to answer. Reweighting, also called post-stratification, gives each city's answers the weight of that city's share of all rides.

```python
"""Chapter 3.9, layer 1: who answers decides what the data says: sampling bias and reweighting."""

import numpy as np
import polars as pl

rng = np.random.default_rng(3)
rides = pl.read_parquet("data/rides.parquet", columns=["city", "distance_km"])

# Every rider's true satisfaction, 1 to 5 stars: it differs by city and falls on long rides
base = {"Lisbon": 3.6, "Madrid": 3.3, "Porto": 3.9, "Seville": 3.8, "Valencia": 3.7}
mood = (
    rides["city"].replace_strict(base).to_numpy()
    - 0.05 * rides["distance_km"].to_numpy()
)
stars = np.clip(np.round(mood + rng.normal(0, 1, len(rides))), 1, 5)
people = rides.with_columns(stars=stars)
truth = stars.mean()
city_share = people["city"].value_counts(normalize=True)


def reweighted(sample: pl.DataFrame) -> float:
    """Weight each city's answers so the cities count as often as in the whole population."""
    by_city = sample.group_by("city").agg(stars=pl.col("stars").mean())
    both = by_city.join(city_share, on="city")
    return float((both["stars"] * both["proportion"]).sum())


def show(name: str, sample: pl.DataFrame, reweight: bool = False) -> None:
    estimate = reweighted(sample) if reweight else sample["stars"].to_numpy().mean()
    print(f"   {name:<38} {len(sample):7,}   {estimate:8.3f} {estimate - truth:+8.3f}")


print(f"1. {len(people):,} rides; true average satisfaction {truth:.3f} stars")
print("2. estimating it                          answers   estimate    error")

# A simple random sample: every ride equally likely to be asked, everyone answers
random = people.sample(1_000, seed=1)
show("random sample", random)
estimates = [people.sample(1_000, seed=s)["stars"].mean() for s in range(500)]
spread = np.quantile(np.abs(np.array(estimates) - truth), 0.95)
print(f"   (95% of 500 random samples land within {spread:.3f} of the truth)")

# Madrid riders are five times as likely to be asked, through a partner in Madrid
weight = np.where(people["city"] == "Madrid", 5.0, 1.0)
asked = rng.choice(len(people), 1_000, replace=False, p=weight / weight.sum())
madrid_heavy = people[asked]
show("Madrid over-sampled", madrid_heavy)
show("  ... reweighted by city", madrid_heavy, reweight=True)

# Everyone is asked; whether they answer depends on how they feel
answer_rate = np.array([0.0, 0.50, 0.30, 0.10, 0.15, 0.30])  # indexed by stars, 1 to 5
answered = people.filter(rng.random(len(people)) < answer_rate[stars.astype(int)])
show("everyone asked, unhappy answer more", answered)
show("  ... reweighted by city", answered, reweight=True)
print("3. share who answered, by true stars:")
asked_count = people["stars"].value_counts().sort("stars")["count"].to_numpy()
answer_count = answered["stars"].value_counts().sort("stars")["count"].to_numpy()
shares = [
    f"{k:.0f}: {a / n:.0%}" for k, a, n in zip(range(1, 6), answer_count, asked_count)
]
print("   " + ",  ".join(shares))
```

Output (`python3 ch3_9_sampling.py`):

```text
1. 1,000,000 rides; true average satisfaction 3.388 stars
2. estimating it                          answers   estimate    error
   random sample                            1,000      3.372   -0.016
   (95% of 500 random samples land within 0.059 of the truth)
   Madrid over-sampled                      1,000      3.229   -0.159
     ... reweighted by city                 1,000      3.424   +0.037
   everyone asked, unhappy answer more    188,667      3.293   -0.094
     ... reweighted by city               188,667      3.299   -0.088
3. share who answered, by true stars:
   1: 50%,  2: 30%,  3: 10%,  4: 15%,  5: 30%
```

**Reading it.**

- **A small random sample is honest.** A thousand random answers missed the true average by 0.016, and 95% of 500 such samples landed within 0.059. Chance makes any one sample a little wrong, but by a known amount that shrinks as the sample grows.
- **Reweighting fixes what it can see.** Asking Madrid riders five times as often pulled the estimate down by 0.159, because Madrid's riders are the least satisfied. Weighting each city by its share of all rides brought the error back to +0.037, within the range of a random sample. It works because the cause of the bias, the city, is recorded.
- **Size does not cure bias.** When everyone was asked and the unhappy answered more often (half of the 1-star riders, a tenth of the 3-star ones), 188,667 answers missed by 0.094: worse than a random sample of only 500 (exercise L1.1). Reweighting by city changed almost nothing, because the bias comes from the satisfaction itself, which no recorded column explains. Only a better design helps, such as following up people who did not answer or checking against an independent source.
- **Models inherit it.** A model trained on these answers learns the world of the people who answered. The same holds for data from the people who use a product, live where the sensors are, or were stopped and searched. The people who are missing are often those most affected by the decisions the data will inform. Recording how a dataset was collected and whom it covers is the first defence; the last layer comes back to it.

## [L1] What makes data personal

Personal data is any information about a person who can be identified, directly or indirectly. Removing names is not enough, because the columns that are left work together:

- **Direct identifiers** name a person on their own: a name, a phone number, an email address, an identity card number.
- **Quasi-identifiers** are ordinary facts that are harmless alone but identify in combination: postcode, birth date, sex, job, car model.
- **Sensitive attributes** are what an attacker wants to learn: a diagnosis, a salary, where someone was at night.

In 2000 Latanya Sweeney estimated from the 1990 United States census that 87% of Americans were probably unique by their five-digit ZIP code, sex and full date of birth. Philippe Golle later found 61% for 1990 and 63% for 2000 with finer data, still a majority. Sweeney had already shown what this means in practice: a released health insurance file without names, joined to a voter list on those three facts, gave her the medical records of the governor of Massachusetts.

The program builds a region of 500,000 riders with postcodes, birth dates and sex, then measures how many people each combination of facts singles out. A table is called k-anonymous, in Sweeney's term, when every person in it shares their combination of quasi-identifiers with at least k − 1 others, so the column "in groups under 5" shows who breaks 5-anonymity. Then it publishes 50,000 rides without names and joins them to a leaked customer file that has names for 40% of the people.

```python
"""Chapter 3.9, layer 2: how few ordinary facts single a person out, and what a join then reveals."""

from datetime import date

import numpy as np
import polars as pl

rng = np.random.default_rng(9)
N = 500_000  # riders living in one region

# 300 postcodes in 30 districts, of uneven size; birth dates of adults aged 18 to 85
codes = [
    f"{d:03d}{c:02d}"
    for d in range(280, 310)
    for c in rng.choice(100, 10, replace=False)
]
weight = rng.lognormal(0, 0.8, len(codes))
first, last = date(1941, 1, 1), date(2008, 1, 1)
days = (last - first).days
people = pl.DataFrame(
    {
        "person": np.arange(N),
        "postcode": rng.choice(codes, N, p=weight / weight.sum()),
        "birth_date": pl.date_range(first, last, eager=True)[rng.integers(0, days, N)],
        "sex": rng.choice(["F", "M"], N),
    }
).with_columns(
    district=pl.col("postcode").str.slice(0, 3),
    birth_year=pl.col("birth_date").dt.year(),
    age_band=(2026 - pl.col("birth_date").dt.year()) // 5 * 5,
)


def groups(cols: list[str]) -> tuple[float, float, int]:
    """Share of people alone in their group, share in groups under 5, smallest group."""
    size = people.group_by(cols).len()["len"].to_numpy()
    return (size == 1).sum() / N, size[size < 5].sum() / N, int(size.min())


print(f"1. {N:,} people; what each set of facts singles out")
print("   facts                               alone   in groups under 5   smallest")
for cols in [
    ["sex"],
    ["birth_year"],
    ["postcode"],
    ["birth_date"],
    ["postcode", "sex"],
    ["postcode", "birth_year", "sex"],
    ["postcode", "birth_date", "sex"],
    ["district", "age_band", "sex"],
]:
    alone, small, smallest = groups(cols)
    print(f"   {' + '.join(cols):<34} {alone:6.1%} {small:19.1%} {smallest:10,}")

# 2. Rides published without names, and a leaked customer file with names for 40%
rides = people.sample(50_000, seed=1).select("person", "postcode", "birth_date", "sex")
register = people.filter(pl.Series(rng.random(N) < 0.4))
keys = ["postcode", "birth_date", "sex"]
candidates = rides.join(register, on=keys, suffix="_named")
per_ride = candidates.group_by("person").agg(
    n=pl.len(), right=(pl.col("person") == pl.col("person_named")).any()
)
single = per_ride.filter(pl.col("n") == 1)
in_register = rides["person"].is_in(register["person"].implode()).to_numpy().mean()
right = single["right"].to_numpy()
wrong = (~right).sum() / len(rides)
print("2. joining 50,000 rides without names to a named file of 40% of people:")
print(f"   riders who are in the named file           {in_register:6.1%}")
print(f"   rides matched to exactly one named person  {len(single) / len(rides):6.1%}")
print(f"     ... to the right person                  {right.sum() / len(rides):6.1%}")
print(f"     ... to the wrong person                  {wrong:6.1%}")
```

Output (`python3 ch3_9_uniqueness.py`):

```text
1. 500,000 people; what each set of facts singles out
   facts                               alone   in groups under 5   smallest
   sex                                  0.0%                0.0%    249,569
   birth_year                           0.0%                0.0%      7,256
   postcode                             0.0%                0.0%        123
   birth_date                           0.0%                0.0%          5
   postcode + sex                       0.0%                0.0%         54
   postcode + birth_year + sex          0.3%                4.9%          1
   postcode + birth_date + sex         94.2%              100.0%          1
   district + age_band + sex            0.0%                0.0%         52
2. joining 50,000 rides without names to a named file of 40% of people:
   riders who are in the named file            40.0%
   rides matched to exactly one named person   40.6%
     ... to the right person                   39.1%
     ... to the wrong person                    1.5%
```

![Each fact alone hides everyone; postcode, birth date and sex single out 94%. python/ch3_9_uniqueness.out, section 1 · 500,000 simulated people](images/09-1-each-fact-alone-hides-everyone-postcode.png)

*python/ch3\_9\_uniqueness.out, section 1 · 500,000 simulated people*

**Reading it.**

- **Each fact alone hides people well.** No one is alone by sex, birth year, postcode or birth date; the smallest groups have 249,569, 7,256, 123 and 5 people.
- **Three facts together single almost everyone out.** Postcode, full birth date and sex leave 94.2% of the people alone in their group, and nobody in a group of 5 or more. There are about 14.7 million possible combinations (300 postcodes, about 24,500 birth dates, two sexes) for 500,000 people, so most combinations hold one person or none. Sweeney's 87% for the United States is lower because a ZIP code there holds far more people than a postcode here.
- **Coarser facts restore the crowd.** Replacing the postcode by its district and the birth date by a five-year age band puts everyone in a group of at least 52. This is generalization, the usual way of reaching k-anonymity, and its price is detail: an analysis that needs exact ages or neighbourhoods can no longer be done. Exercise L1.2 shows that keeping the birth month still leaves 27.1% alone.
- **A join turns uniqueness into names.** The leaked file names 40.0% of the riders. Joining on the three facts matched 40.6% of the rides to exactly one named person, 39.1% to the right one. Almost everyone who could be named was named, and 1.5% of the rides were pinned on someone else, which is its own harm.
- **Any column can be a quasi-identifier.** Ride data has more of them than this table: the start of a ride near home every morning and near work every evening identifies a person as well as a birth date does. Whether data is personal depends on what can be joined to it, now or later, and not only on what it contains.

## [L2] Pseudonyms are not anonymity

A common way to "anonymize" a dataset is to replace each identifier with its hash: the same phone number always becomes the same string of hexadecimal digits, so records can still be joined and counted, and the number itself is gone. A cryptographic hash such as SHA-256 cannot be run backwards. It can, however, be run forwards on every possible input, and identifiers have few possible values. In 2014 New York City released 173 million taxi trips with the drivers' licence and medallion numbers hashed with MD5. Licence numbers had only about two million possible values, and Vijay Pandurangan reversed the whole release in under two hours.

The GDPR calls data like this pseudonymised and says plainly, in Recital 26, that it is still information about an identifiable person: anyone with the extra information, here the list of possible phone numbers, can attribute it again. Only data that no longer relates to an identifiable person is anonymous and outside the regulation. The program publishes 10,000 riders under the SHA-256 hash of their Spanish mobile number, which has 9 digits and starts with 6 or 7, then tries every number in a slice of one million, a two-hundredth of that space. It does the same against a keyed hash, HMAC-SHA-256, whose output depends on a secret key as well as the number.

```python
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
```

Output (`python3 ch3_9_pseudonyms.py`, the fourth of four runs):

```text
1. 10,000 riders published under SHA-256 of their phone number
   for example 649873989 -> ecbdea45e146570105beb367...
2. trying all 1,000,000 numbers that start with 600:
   0.45 s, 2.2 million hashes per second
   pseudonyms reversed: 54 of the 54 that start with 600
   all 200 million numbers at this speed: 1.5 minutes on one core
3. against HMAC-SHA-256 with a secret key: 0 reversed
   the owner still gets the same pseudonym every time: 4bb82cd9df904377d8ab1f38...
```

**Reading it.**

- **A hash of a small space is a lookup table.** Every rider whose number starts with 600 was recovered, 54 of 54, in 0.37 to 0.47 s over four runs. At that speed the whole space of 200 million numbers takes about a minute and a quarter on one core of a laptop, and the Rust program below does it in under half a minute.
- **A keyed hash resists the same attack.** Without the key, hashing candidate numbers produces nothing that matches, and the key cannot be guessed. The owner still gets a stable pseudonym, so records can be joined. The protection is only as good as the key's protection, and the data stays pseudonymised, and therefore personal data, for anyone who has the key.
- **Pseudonyms still link.** Even an unbreakable pseudonym keeps all of a person's records together, and the quasi-identifiers of the previous layer remain. A rider whose pseudonym appears every weekday from the same street to the same office can be named without reversing anything.
- **Shortening the hash does not help much.** Keeping only the first six hexadecimal digits leaves about 12 phone numbers per pseudonym (exercise L2.3), a small crowd that any extra fact shrinks to one.

Attackers do not need to be clever, only fast. The Rust program implements SHA-256 directly from its standard, FIPS 180-4, checked against the standard's test values, and runs the search on all 200 million numbers on both cores. Each candidate fits in a single 64-byte block, so the search fills one block in place and compresses it once, without allocating anything.

```rust
//! SHA-256 written out from its standard (FIPS 180-4), and a search over phone numbers.

use std::collections::HashSet;

const K: [u32; 64] = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
];
const H0: [u32; 8] = [
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19,
];

/// Mix one 64-byte block into the state: 64 rounds of rotations, additions and choices.
fn compress(state: &mut [u32; 8], block: &[u8; 64]) {
    let mut w = [0u32; 64];
    for i in 0..16 {
        w[i] = u32::from_be_bytes([
            block[4 * i],
            block[4 * i + 1],
            block[4 * i + 2],
            block[4 * i + 3],
        ]);
    }
    for i in 16..64 {
        let s0 = w[i - 15].rotate_right(7) ^ w[i - 15].rotate_right(18) ^ (w[i - 15] >> 3);
        let s1 = w[i - 2].rotate_right(17) ^ w[i - 2].rotate_right(19) ^ (w[i - 2] >> 10);
        w[i] = w[i - 16]
            .wrapping_add(s0)
            .wrapping_add(w[i - 7])
            .wrapping_add(s1);
    }
    let [mut a, mut b, mut c, mut d, mut e, mut f, mut g, mut h] = *state;
    for i in 0..64 {
        let s1 = e.rotate_right(6) ^ e.rotate_right(11) ^ e.rotate_right(25);
        let ch = (e & f) ^ (!e & g);
        let t1 = h
            .wrapping_add(s1)
            .wrapping_add(ch)
            .wrapping_add(K[i])
            .wrapping_add(w[i]);
        let s0 = a.rotate_right(2) ^ a.rotate_right(13) ^ a.rotate_right(22);
        let maj = (a & b) ^ (a & c) ^ (b & c);
        (h, g, f, e) = (g, f, e, d.wrapping_add(t1));
        (d, c, b, a) = (c, b, a, t1.wrapping_add(s0.wrapping_add(maj)));
    }
    for (s, v) in state.iter_mut().zip([a, b, c, d, e, f, g, h]) {
        *s = s.wrapping_add(v);
    }
}

fn digest(state: [u32; 8]) -> [u8; 32] {
    let mut out = [0u8; 32];
    for (i, v) in state.iter().enumerate() {
        out[4 * i..4 * i + 4].copy_from_slice(&v.to_be_bytes());
    }
    out
}

/// SHA-256 of a message: pad with a 1 bit, zeros and the length in bits, then compress.
pub fn sha256(message: &[u8]) -> [u8; 32] {
    let mut data = message.to_vec();
    data.push(0x80);
    while data.len() % 64 != 56 {
        data.push(0);
    }
    data.extend_from_slice(&(message.len() as u64 * 8).to_be_bytes());
    let mut state = H0;
    for block in data.as_chunks::<64>().0 {
        compress(&mut state, block);
    }
    digest(state)
}

/// Hash every number in start..end written as 9 digits; return those whose hash is a target.
pub fn search(start: u64, end: u64, targets: &HashSet<[u8; 32]>) -> Vec<u64> {
    let mut block = [0u8; 64]; // one block holds the digits, the padding and the length
    block[9] = 0x80;
    block[56..].copy_from_slice(&72u64.to_be_bytes());
    let mut found = Vec::new();
    for n in start..end {
        let mut m = n;
        for i in (0..9).rev() {
            block[i] = b'0' + (m % 10) as u8;
            m /= 10;
        }
        let mut state = H0;
        compress(&mut state, &block);
        if targets.contains(&digest(state)) {
            found.push(n);
        }
    }
    found
}

#[cfg(test)]
mod tests {
    use super::*;

    fn hex(d: [u8; 32]) -> String {
        d.iter().map(|b| format!("{b:02x}")).collect()
    }

    #[test]
    fn matches_the_standard_test_vectors() {
        let empty = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855";
        let abc = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad";
        let million_a = "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0";
        assert_eq!(hex(sha256(b"")), empty);
        assert_eq!(hex(sha256(b"abc")), abc);
        assert_eq!(hex(sha256(&vec![b'a'; 1_000_000])), million_a);
    }

    #[test]
    fn search_finds_a_planted_number() {
        let targets = HashSet::from([sha256(b"612345678")]);
        assert_eq!(
            search(612_345_000, 612_346_000, &targets),
            vec![612_345_678]
        );
    }
}
```

```rust
//! Read the published hashes from ch3_9_pseudonyms.py and try every Spanish mobile number.

use std::collections::HashSet;
use std::fs;
use std::thread;
use std::time::Instant;

use ch3_9::search;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let text = fs::read_to_string("../../python/data/phone_hashes.txt")?;
    let mut targets = HashSet::new();
    for line in text.lines() {
        let mut d = [0u8; 32];
        for (i, byte) in d.iter_mut().enumerate() {
            *byte = u8::from_str_radix(&line[2 * i..2 * i + 2], 16)?;
        }
        targets.insert(d);
    }
    let (start, end) = (600_000_000u64, 800_000_000u64);
    let threads = thread::available_parallelism()?.get() as u64;
    let step = (end - start).div_ceil(threads);
    let clock = Instant::now();
    let mut found: Vec<u64> = thread::scope(|s| {
        let jobs: Vec<_> = (0..threads)
            .map(|t| {
                let (a, b) = (start + t * step, (start + (t + 1) * step).min(end));
                let targets = &targets;
                s.spawn(move || search(a, b, targets))
            })
            .collect();
        jobs.into_iter().flat_map(|j| j.join().unwrap()).collect()
    });
    let sec = clock.elapsed().as_secs_f64();
    found.sort_unstable();
    let lines: Vec<String> = found.iter().map(|n| n.to_string()).collect();
    fs::write(
        "../../python/data/phones_found_rust.txt",
        lines.join("\n") + "\n",
    )?;
    println!("{} hashes to reverse, {} threads", targets.len(), threads);
    println!(
        "all 200 million numbers in {sec:.1} s, {:.1} million hashes per second",
        (end - start) as f64 / sec / 1e6
    );
    println!("phone numbers recovered: {}", found.len());
    Ok(())
}
```

Output (`cargo run --release` in rust/ch3\_9, the fourth of four runs), then `cargo test --release`:

```text
10000 hashes to reverse, 2 threads
all 200 million numbers in 25.7 s, 7.8 million hashes per second
phone numbers recovered: 10000

running 2 tests
..
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

**Reading it.**

- **Every rider is named.** All 10,000 phone numbers come back, the same numbers Python generated (exercise L4.6), in 25.7 to 28.9 s over four runs.
- **Python was not the slow part.** Python's hashlib calls compiled, optimized C code, so Python hashed 2.5 to 2.7 million numbers per second on one core, against 3.9 per core in this plain Rust. The two cores, not the language, make Rust three times as fast here. Specialized hardware is much faster still, which is why the size of the space of possible inputs, not the choice of hash function, decides whether a pseudonym can be reversed.

## [L3] Differential privacy

Hashing and generalization try to make records harder to link, and each attack above found a way around them. Differential privacy, defined in 2006 by Cynthia Dwork, Frank McSherry, Kobbi Nissim and Adam Smith, makes a different kind of promise. It is a promise about results rather than records: whatever is published must be almost equally likely whether or not any one person's data was used. Formally, a randomized mechanism M is ε-differentially private if, for any two datasets D and D′ that differ in one person and any set S of possible outputs, P(M(D) ∈ S) ≤ e^ε · P(M(D′) ∈ S). The number ε is the privacy loss: the smaller it is, the less anyone can learn about an individual from the output, whatever else they already know.

The simplest mechanism adds noise from the Laplace distribution, whose density is proportional to e^(−|x|/b), with scale b = sensitivity / ε. The sensitivity is the most that one person can change the true answer: 1 for a count, or the largest allowed value for a sum. Privacy losses add up over questions, a property called composition, so a system must keep a budget and stop answering once it is spent. The United States Census Bureau protected the published results of the 2020 census with a system of this kind, its TopDown algorithm.

The program first shows why noise is needed at all: two totals that look harmless give away one rider's rating exactly. Then it answers counts with Laplace noise and lets an attacker who knows every other rating guess whether Ana gave 1 star. When both answers are equally likely beforehand, no attacker can be right more often than e^ε / (1 + e^ε).

```python
"""Chapter 3.9, layer 4: a differencing attack, the Laplace mechanism, and a privacy budget."""

from datetime import date

import numpy as np
import polars as pl

rng = np.random.default_rng(6)
rides = pl.read_parquet("data/rides.parquet").drop_nulls("rating")

# 1. Two harmless-looking totals, with and without one rider, reveal that rider's rating
porto = (pl.col("city") == "Porto") & (pl.col("start").dt.date() == date(2026, 1, 3))
day = rides.filter(porto)
ana = day.row(0, named=True)  # the attacker knows Ana rode in Porto that day
rest = day.filter(pl.col("ride_id") != ana["ride_id"])
total, others = day["rating"].to_numpy().sum(), rest["rating"].to_numpy().sum()
print(f"1. sum of ratings in Porto on 3 January: {total}; without Ana's ride: {others}")
print(f"   so Ana gave {total - others} stars (she really gave {ana['rating']})")

# 2. Counts answered with Laplace noise; the attacker knows every rating but Ana's
ones = int((rest["rating"] == 1).sum())  # 1-star ratings of everyone but Ana
print("2. guessing whether Ana gave 1 star from one noisy count of 1-star ratings")
print("   epsilon   attacker right   best possible e^eps / (1 + e^eps)")
for eps in [0.1, 0.5, 1.0, 2.0, 5.0]:
    gave_one = rng.random(200_000) < 0.5
    answer = ones + gave_one + rng.laplace(0, 1 / eps, len(gave_one))
    right = np.mean((answer > ones + 0.5) == gave_one)
    print(f"   {eps:7.1f} {right:16.1%} {np.exp(eps) / (1 + np.exp(eps)):20.1%}")

# 3. The same noise is small next to large counts and large next to small ones
eps = 1.0
print(f"3. counts of 1-star ratings, epsilon {eps}: median error relative to the count")
one_star = rides.filter(pl.col("rating") == 1).with_columns(
    day=pl.col("start").dt.date(), hour=pl.col("start").dt.hour()
)
for name, keys in [
    ("per city", ["city"]),
    ("per city and day", ["city", "day"]),
    ("per city, day and hour", ["city", "day", "hour"]),
]:
    # sorted, so that each count gets the same noise draw in every run
    counts = one_star.group_by(keys).len().sort(keys)["len"].to_numpy()
    error = np.median(np.abs(rng.laplace(0, 1 / eps, len(counts))) / counts)
    size = f"{len(counts):,} counts of median {np.median(counts):,.0f}"
    print(f"   {name:<23} {size:<28} {error:7.2%}")

# 4. Asking the same question 1,000 times and averaging spends 1,000 times the budget
gave_one = rng.random(2_000) < 0.5
answers = ones + gave_one[:, None] + rng.laplace(0, 1 / eps, (2_000, 1_000))
right = np.mean((answers.mean(axis=1) > ones + 0.5) == gave_one)
print(f"4. 1,000 answers at epsilon {eps} each, averaged: attacker right {right:.1%}")
print(f"   total privacy loss: epsilon {1_000 * eps:.0f}")


class Budget:
    """Answers noisy counts until the privacy budget is spent, then refuses."""

    def __init__(self, epsilon: float) -> None:
        self.left = epsilon

    def count(self, true_count: int, epsilon: float) -> float:
        if epsilon > self.left + 1e-12:
            raise PermissionError(
                f"{self.left:.1f} of the budget left, {epsilon} asked"
            )
        self.left -= epsilon
        return true_count + rng.laplace(0, 1 / epsilon)


budget = Budget(epsilon=1.0)
print(f"   with a total budget of 1: first answer {budget.count(ones, 1.0):.1f}")
try:
    budget.count(ones, 1.0)
except PermissionError as err:
    print(f"   second answer refused: {err}")
```

Output (`python3 ch3_9_privacy.py`):

```text
1. sum of ratings in Porto on 3 January: 4193; without Ana's ride: 4191
   so Ana gave 2 stars (she really gave 2)
2. guessing whether Ana gave 1 star from one noisy count of 1-star ratings
   epsilon   attacker right   best possible e^eps / (1 + e^eps)
       0.1            52.3%                52.5%
       0.5            61.0%                62.2%
       1.0            69.8%                73.1%
       2.0            81.7%                88.1%
       5.0            95.9%                99.3%
3. counts of 1-star ratings, epsilon 1.0: median error relative to the count
   per city                5 counts of median 25,523      0.00%
   per city and day        450 counts of median 282       0.18%
   per city, day and hour  10,798 counts of median 13     4.92%
4. 1,000 answers at epsilon 1.0 each, averaged: attacker right 100.0%
   total privacy loss: epsilon 1000
   with a total budget of 1: first answer 261.5
   second answer refused: 0.0 of the budget left, 1.0 asked
```

![At epsilon 1 this attacker is right 70% of the time; no attacker can beat 73%. python/ch3_9_privacy.out, section 2 · 200,000 simulated guesses for each epsilon](images/09-2-at-epsilon-1-this-attacker-is.png)

*python/ch3\_9\_privacy.out, section 2 · 200,000 simulated guesses for each epsilon*

**Reading it.**

- **Exact aggregates are not automatically safe.** The sums of ratings in Porto on 3 January, with and without Ana's ride, differ by 2, which is her rating. Any system that answers exact totals over groups chosen by the person asking can be made to reveal one person this way. This is called a differencing attack.
- **ε sets how much an attacker can learn.** With ε = 0.1 the attacker, who knows every other rating, is right 52.3% of the time, barely better than a coin. With ε = 1 the attacker is right 69.8% of the time, and with ε = 5, 95.9%. Each stays below the bound of 52.5%, 73.1% and 99.3%, which holds for every attacker, whatever else they know: that is the guarantee.
- **The same noise is cheap for large groups and costly for small ones.** With ε = 1 the noise is typically about 1 in size. That is nothing next to a city's 25,523 one-star ratings, small next to the 282 of a city on one day (0.18% error), and noticeable next to the 13 of a city in one hour (4.92%). Differential privacy protects people by blurring precisely the statistics that describe only a few of them. Exercise L3.4 shows the same for averages: a private average fare is right to a tenth of a cent over Madrid's 349,767 rides, and off by almost a euro over 100.
- **The budget is part of the mechanism.** Asking the same question 1,000 times at ε = 1 and averaging the answers lets the attacker be right 100.0% of the time, because the total privacy loss is ε = 1,000, which protects nothing. The Budget class refuses the second question once ε = 1 is spent. Choosing ε, and how the budget is shared between users, questions and releases, is a policy decision as much as a technical one.

The same idea extends to training models. Differentially private training clips the gradient of every example and adds noise to each update, so that the trained model, like a published count, depends only a little on any one person. Libraries such as OpenDP and Google's differential privacy library provide tested mechanisms and budget accounting. Writing them by hand for production is risky, since small details such as floating-point rounding can break the guarantee.

## [L4] Deleting data

The GDPR gives people the right to have their personal data erased without undue delay in a range of situations (Article 17). It also requires that personal data be kept no longer than necessary for its purpose, a principle called storage limitation (Article 5). Deleting a row from the current table is the easy part. A person's data also lives in older versions of the table, in backups and logs, in derived tables and features, in exports sent to other teams, and in models trained on it. A deletion request has to reach all of them, which is only possible if lineage (chapter [3.8](08-data-at-scale.md)) records where the data went.

Models are the hardest case. Retraining from scratch without the person removes their influence exactly, but costs a full training run for every request. SISA training (sharded, isolated, sliced, aggregated), proposed by Lucas Bourtoule and colleagues in 2021, splits the training data into shards, trains one model per shard and combines their predictions. Forgetting a person then means retraining only the shard that held them. The program erases a rider from the versioned table format of chapter [3.8](08-data-at-scale.md), then compares one model with ten shard models trained on 400,000 riders.

```python
"""Chapter 3.9, layer 5: erasing a person from a versioned table, and from a model (SISA)."""

import shutil
import time
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.ensemble import (  # type: ignore[import-untyped]
    HistGradientBoostingClassifier,
)
from sklearn.metrics import roc_auc_score  # type: ignore[import-untyped]

from ch3_8_table import Table

# 1. Rides of 50,000 riders in a versioned table; rider 4242 asks to be erased
rides = pl.read_parquet("data/rides.parquet").with_columns(
    rider=pl.col("ride_id") % 50_000
)
root = Path("data/lake/erasure")
shutil.rmtree(root, ignore_errors=True)
table = Table(root)
for m in [1, 2, 3]:
    table.append(rides.filter(pl.col("start").dt.month() == m))
before = table.version()
table.delete(pl.col("rider") == 4242)


def rows_of_4242(version: int) -> int:
    return table.read(version).filter(pl.col("rider") == 4242).height


print("1. rides of rider 4242 in each version of the table")
print(f"   before the request (version {before}): {rows_of_4242(before)}")
after = table.version()
print(f"   after the delete (version {after}): {rows_of_4242(after)}")
print(f"   ... but version {before} can still be read: {rows_of_4242(before)} rides")
removed = table.vacuum(keep_from=table.version())
files_left = sorted(root.glob("*.parquet"))
left = pl.read_parquet(files_left).filter(pl.col("rider") == 4242)
print(
    f"   after vacuum: {removed} files deleted, rides of 4242 in any file: {left.height}"
)

# 2. A model trained on riders must forget some of them
rng = np.random.default_rng(10)
n = 450_000
X = rng.normal(size=(n, 8))
logit = X[:, 0] - 0.8 * X[:, 1] + 0.6 * X[:, 2] * X[:, 3] + 0.5 * np.sin(2 * X[:, 4])
y = rng.random(n) < 1 / (1 + np.exp(-logit))
train, test = np.arange(400_000), np.arange(400_000, n)
SHARDS = 10
shard_of = rng.integers(0, SHARDS, len(train))  # each rider is in exactly one shard


def fit(rows: np.ndarray) -> HistGradientBoostingClassifier:
    model = HistGradientBoostingClassifier(early_stopping=False, random_state=0)
    return model.fit(X[rows], y[rows])


def timed_fit(rows: np.ndarray) -> tuple[HistGradientBoostingClassifier, float]:
    t0 = time.perf_counter()
    model = fit(rows)
    return model, time.perf_counter() - t0


whole, whole_sec = timed_fit(train)
shards = [timed_fit(train[shard_of == s]) for s in range(SHARDS)]
shard_sec = float(np.mean([sec for _, sec in shards]))


def sisa_predict(models: list[HistGradientBoostingClassifier]) -> np.ndarray:
    """The shards vote: the mean of their probabilities."""
    return np.mean([m.predict_proba(X[test])[:, 1] for m in models], axis=0)


auc_whole = roc_auc_score(y[test], whole.predict_proba(X[test])[:, 1])
auc_sisa = roc_auc_score(y[test], sisa_predict([m for m, _ in shards]))
print("2. one model against 10 shard models (SISA), 400,000 training riders")
print(f"   one model    test AUC {auc_whole:.3f}, training {whole_sec:5.2f} s")
print(f"   10 shards    test AUC {auc_sisa:.3f}, training {shard_sec:5.2f} s per shard")

# Forget one rider, then 100 riders: retrain only the shards that held them
for count in [1, 100]:
    gone = rng.choice(train, count, replace=False)
    keep = train[~np.isin(train, gone)]
    touched = np.unique(shard_of[np.isin(train, gone)])
    _, full_sec = timed_fit(keep)
    redo = sum(timed_fit(keep[shard_of[keep] == s])[1] for s in touched)
    print(
        f"   forget {count:3d}: retrain one model {full_sec:5.2f} s;"
        f" retrain {len(touched):2d} of {SHARDS} shards {redo:5.2f} s"
    )
```

Output (`python3 ch3_9_deletion.py`, the fourth of four runs):

```text
1. rides of rider 4242 in each version of the table
   before the request (version 2): 20
   after the delete (version 3): 0
   ... but version 2 can still be read: 20 rides
   after vacuum: 3 files deleted, rides of 4242 in any file: 0
2. one model against 10 shard models (SISA), 400,000 training riders
   one model    test AUC 0.800, training  1.68 s
   10 shards    test AUC 0.801, training  0.28 s per shard
   forget   1: retrain one model  1.80 s; retrain  1 of 10 shards  0.32 s
   forget 100: retrain one model  1.39 s; retrain 10 of 10 shards  2.25 s
```

**Reading it.**

- **Deleting is not erasing.** After the delete, the current version holds none of rider 4242's 20 rides, but version 2 still holds them all, and so would any backup of its files. Only vacuum, which deletes the files that no kept version needs, erased them: it removed the 3 files that the delete had rewritten, and no file holds the rider any more. The price is time travel to the versions before the request, so deletion and retention policies have to be designed together.
- **Shards make one deletion cheap.** Ten shard models predicted as well as one model trained on everything here, with an AUC of 0.801 against 0.800; on harder tasks the shards usually lose a little accuracy. Forgetting one rider meant retraining one shard, in 0.23 to 0.32 s over four runs, against 1.32 to 1.80 s for the whole model. SISA also slices each shard and saves the model after each slice, so that only the training done after the deleted record has to be repeated.
- **Batches undo the saving.** A hundred riders were spread over all ten shards, so a batch of a hundred requests retrained everything: 2.25 to 2.81 s for the ten shards, more than the 1.39 to 1.66 s of one model. Handling requests as they arrive, or grouping data so that people likely to leave together share a shard, keeps the saving. Exercise L4.5 shows that more shards make each retraining faster, at little cost in accuracy on this task.
- **Exact or approximate.** Retraining, whole or by shard, removes a person's influence exactly. Faster methods of approximate unlearning adjust a trained model instead, and are only as trustworthy as their proof or their audit. Membership inference, in the next layer, is one way to test whether a deleted person still leaves a trace.

## [L5] Models remember, and the rules around data

A trained model is a summary of its training data, and some summaries keep too much. A membership inference attack asks whether a given record was in a model's training data. Reza Shokri and colleagues showed in 2017 that models built with commercial machine-learning services were open to such attacks. Nicholas Carlini and colleagues later extracted hundreds of verbatim sequences from the training data of the GPT-2 language model, some of which appeared in only one document. When being in the training data is itself sensitive, as for the patients of a clinic, a model can leak personal data without ever printing a record.

The simplest attack uses the model's confidence, since models tend to be more confident on the examples they were trained on. The program trains three models on half of 8,000 riders and attacks each with this score. The attack AUC measures how well the confidence separates the riders used in training from the others; 0.5 is no better than chance.

```python
"""Chapter 3.9, layer 6: a model can reveal who was in its training data (membership inference)."""

import numpy as np
from sklearn.ensemble import RandomForestClassifier  # type: ignore[import-untyped]
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.metrics import roc_auc_score  # type: ignore[import-untyped]

rng = np.random.default_rng(14)
n = 8_000
X = rng.normal(size=(n, 8))
logit = X[:, 0] - 0.8 * X[:, 1] + 0.6 * X[:, 2] * X[:, 3] + 0.5 * np.sin(2 * X[:, 4])
y = (rng.random(n) < 1 / (1 + np.exp(-logit))).astype(int)
member = np.arange(n) < n // 2  # the first half trains the model; the rest never seen

models = {
    "forest, leaves of 1 rider or more": RandomForestClassifier(300, random_state=0),
    "forest, leaves of 50 or more": RandomForestClassifier(
        300, min_samples_leaf=50, random_state=0
    ),
    "logistic regression": LogisticRegression(),
}
print("model                             train acc   test acc   attack AUC   surest 5%")
for name, model in models.items():
    model.fit(X[member], y[member])
    p_true = model.predict_proba(X)[np.arange(n), y]  # confidence in the true label
    train_acc = model.score(X[member], y[member])
    test_acc = model.score(X[~member], y[~member])
    # The attacker guesses "was in the training data" when the confidence is high
    attack = roc_auc_score(member, p_true)
    surest = member[np.argsort(-p_true)[: n // 20]].mean()  # share who really were in
    print(f"{name:<33} {train_acc:9.3f} {test_acc:10.3f} {attack:12.3f} {surest:11.1%}")
```

Output (`python3 ch3_9_membership.py`):

```text
model                             train acc   test acc   attack AUC   surest 5%
forest, leaves of 1 rider or more     1.000      0.704        0.884       96.0%
forest, leaves of 50 or more          0.745      0.700        0.527       56.0%
logistic regression                   0.698      0.697        0.496       47.5%
```

**Reading it.**

- **Memorizing is useless and leaky.** The forest whose leaves may hold a single rider is right about 100.0% of its training riders and 70.4% of new ones. That is no better on new riders than the forest with leaves of at least 50 (70.0%) or logistic regression (69.7%). Yet its confidence separates training riders from the others with an AUC of 0.884, and 96.0% of the riders it is surest about were in its training data. The two simpler models leak almost nothing, with attack AUCs of 0.527 and 0.496.
- **The gap between training and test accuracy is a warning light.** Exercise L5.7 varies the leaf size. As the gap shrinks from 0.296 to 0.028, the attack AUC falls from 0.884 to 0.515, while test accuracy barely moves. Choosing the simplest model that does the job is good for privacy too.
- **Generalizing well is not a guarantee.** A model that does well on new data can still memorize rare records, and large models do. Differentially private training is the method that comes with a proof; an attack like this one is an audit, not a certificate. The same audit applies to synthetic data (chapter [3.7](07-labeling-and-annotation.md), where copied records sat at distance 0 from real ones) and to checking that an unlearning step really worked.

### The rules around data

The measurements of this chapter feed decisions that are partly legal and partly ethical. They are summarized here for orientation; the texts themselves, and a lawyer, decide.

- **Principles.** Article 5 of the GDPR lists the principles for processing personal data: lawfulness, fairness and transparency; purpose limitation; data minimisation; accuracy; storage limitation; integrity and confidentiality; and accountability for showing compliance. Processing also needs a lawful basis, of which consent is one. Data collected to run rides is not automatically available for another purpose, such as training a model that prices insurance; the new purpose has to be compatible with the original one or have its own basis.
- **Data governance for AI.** The EU AI Act requires providers of high-risk AI systems to manage their training, validation and test data (Article 10). That covers how the data was collected and where it came from, how it was prepared, labelled and cleaned, and an examination for biases. It also requires data that is relevant, sufficiently representative and, to the best extent possible, free of errors and complete for the intended purpose. Each layer of this part maps onto one of these duties.
- **Licences and terms.** Public is not the same as free to use. Datasets come with licences: some require attribution, some forbid commercial use. Websites have terms of use, and copyright, database rights and data protection law all apply to data gathered from the web. Record the source and licence of every dataset, and check them before training, not after.
- **Documentation.** Timnit Gebru and colleagues proposed datasheets for datasets: for every dataset, why it was created, what it contains, how and by whom it was collected, what consent was given, how it was cleaned and labelled, what it should and should not be used for, and who maintains it. The first layer of this chapter showed why "whom it covers" belongs on that list.
- **The people who label data.** Much annotation and content moderation is done by remote workers paid per task, often with little security or recourse, as Mary Gray and Siddharth Suri documented in *Ghost Work* (2019). Responsible practice pays for the real time a task takes, measured in a pilot (chapter [3.7](07-labeling-and-annotation.md)). It gives clear instructions and a way to ask questions and contest rejections. It limits and supports exposure to disturbing content, and it credits the work.
- **Security.** Clever attacks make good examples, but plain leaks and over-broad access are at least as dangerous. Access control, encryption, logging of who reads what, and deleting what is no longer needed protect people better than any later repair.

## Summary

- Who answers decides what the data says. A random sample of 1,000 missed the true average by 0.016, while 188,667 answers from volunteers missed it by 0.094. Reweighting repairs bias that has a recorded cause, as when Madrid was over-sampled (−0.159 became +0.037), but not bias caused by the answer itself.
- Removing names does not make data anonymous. Postcode, birth date and sex single out 94.2% of 500,000 people, and a join with a named file re-identified 39.1% of the rides. Generalizing to district, age band and sex put everyone in a group of at least 52.
- Hashing identifiers from a small space can be reversed: all 10,000 hashed phone numbers fell in 26 to 29 s. Keyed hashes resist that attack, but pseudonymised data remains personal data.
- Differential privacy bounds what anyone can learn about one person. At ε = 1 an attacker who knew every other rating was right 69.8% of the time, under the bound of 73.1%. The noise is negligible for large groups and large for small ones, and a budget has to stop repeated questions.
- Erasure has to reach old versions, backups, derived data and models. Vacuum ends time travel to older versions. Sharded training retrains one shard in 0.23 to 0.32 s instead of the whole model in 1.32 to 1.80 s, when requests come one at a time.
- Models can reveal who trained them: a forest that memorized its data, no more accurate than simpler models, gave a membership attack an AUC of 0.884. Purpose, lawful basis, licences, documentation and fair treatment of annotators belong in every data project.

## Cheat sheet

| Task | Code |
| --- | --- |
| Reweight group means to known population shares | `(by_city["stars"] * by_city["proportion"]).sum()` after a join on the group |
| Share of people unique on some columns | `(df.group_by(cols).len()["len"] == 1).sum() / len(df)` |
| Keyed pseudonym | `hmac.new(key, value.encode(), hashlib.sha256).hexdigest()` |
| Laplace mechanism for a count | `count + rng.laplace(0, 1 / epsilon)` |
| Laplace mechanism for a clipped sum | `np.minimum(x, cap).sum() + rng.laplace(0, cap / epsilon)` |
| Best success of any attacker at ε, even odds | `np.exp(eps) / (1 + np.exp(eps))` |
| Delete a person and purge old versions | `table.delete(cond)`, then `table.vacuum(keep_from=table.version())` |
| SISA prediction from shard models | `np.mean([m.predict_proba(X)[:, 1] for m in models], axis=0)` |
| Membership inference by confidence | `roc_auc_score(member, model.predict_proba(X)[np.arange(n), y])` |

## Exercises

**L1.1.** How many random answers estimate the average satisfaction as well as the 188,667 answers of volunteers? Try random samples of 100, 250, 500 and 1,000.

**L1.2.** Replace the full birth date with the birth month; then, separately, replace the postcode with the district. How many people are still alone in their group?

**L2.3.** Publish only the first six hexadecimal digits of each hash. How many numbers starting with 600 look like a published pseudonym, and how many numbers share each short pseudonym across all 200 million?

**L3.4.** Release the average fare of Madrid and of Seville with ε = 1, clipping fares at 30 euros and splitting the budget equally between the sum and the count. Compare the result over all rides with the result over the first 100.

**L4.5.** Train with 5, 10, 20 and 50 shards. How do accuracy and the time to retrain one shard change?

**L4.6.** Check that Rust recovers exactly the phone numbers that Python generated, and compare their speeds.

**L5.7.** Train the forest with leaf sizes of 1, 2, 5, 10, 20, 50 and 100. How do training accuracy, test accuracy and the attack AUC move?

**Answer sketches.** The numbers come from `ch3_9_exercise_check.py`, whose output is saved as `ch3_9_exercise_check.out`.

- **L1.1.** The 95% error band of a random sample is 0.203 with 100 answers, 0.116 with 250, 0.084 with 500 and 0.059 with 1,000. About 500 random answers already beat the error of 0.094 of 188,667 volunteers. A random sample's error falls in proportion to one over the square root of its size; a bias does not fall at all.
- **L1.2.** Postcode, birth month and sex leave 27.1% of people alone and 83.4% in groups under 5. District, full birth date and sex leave 69.5% alone and 99.9% in groups under 5. Coarsening one fact is not enough while another stays precise: k-anonymity needs the combination generalized until every group is large enough.
- **L2.3.** 671 numbers starting with 600 look like one of the short pseudonyms; 54 of them are real riders and 617 only look like them. Across all 200 million numbers, about 11.9 numbers share each short pseudonym. Truncation turns a unique key into a small crowd that any further fact narrows again, and it also makes some real riders collide, which breaks joins the data may need.
- **L3.4.** Over all 349,767 Madrid rides, the private average is 7.080 against a true 7.081; over 100 rides it is 6.462 against 7.418. Over all 99,963 Seville rides, both are 5.673; over 100 rides, 6.287 against 5.612. Clipping bounds how much one rider can change the sum, which sets the noise; fares above 30 euros are so rare here that clipping changes almost nothing. Small groups need a larger ε, or no release at all.
- **L4.5.** With 5, 10, 20 and 50 shards the test AUC is 0.800, 0.800, 0.802 and 0.802, and one shard takes 0.44, 0.31, 0.24 and 0.18 s to retrain in one run. Each shard still has plenty of data for this task; on a harder task, or with less data per shard, accuracy would drop. The time per shard stops shrinking because each training run has a fixed cost.
- **L4.6.** Rust recovers all 10,000 numbers, exactly those in phones.txt. Over four runs each, Python hashes a million numbers in 0.37 to 0.47 s on one core, 2.1 to 2.7 million per second, and Rust all 200 million in 25.7 to 28.9 s on two cores, 6.9 to 7.8 million per second.
- **L5.7.** From leaf size 1 to 100, training accuracy falls from 1.000 to 0.728 and the attack AUC from 0.884 to 0.515, while test accuracy stays between 0.699 and 0.708. Test accuracy is highest at leaf size 10, where the attack AUC is already down to 0.597. Larger leaves give up a little accuracy for almost no leakage.

## Interview questions

**L1. A customer survey got 200,000 responses. Why might it still be wrong?** Because the people who answered may differ from those who did not, in ways related to the answer. Size shrinks random error, not bias; the Literary Digest's 2.4 million ballots in 1936 picked the wrong winner. Check who answered against known facts about everyone asked, reweight by the factors that explain the difference, follow up a random subset of those who did not answer, and compare with an independent source.

**L1. What is the difference between anonymous and pseudonymised data?** Pseudonymised data has identifiers replaced, but it can still be attributed to a person with additional information, such as a key, a list of possible values or other datasets. Under the GDPR it remains personal data. Anonymous data can no longer be linked to an identifiable person by any means reasonably likely to be used. Hashing identifiers from a small space, or keeping quasi-identifiers such as postcode and birth date, usually leaves data pseudonymised at best.

**L2. How would you share a dataset of customer trips with outside researchers?** Start from the question they need answered and share as little as answers it: aggregates rather than records where possible. Drop direct identifiers and generalize quasi-identifiers such as locations, times and ages until groups are large, then measure uniqueness and test a linkage attack against data the researchers could hold. For statistics, consider differential privacy; for record-level access, a secure environment and a contract. Keyed pseudonyms keep records joinable without revealing identities.

**L3. Explain differential privacy and ε to a product manager.** Whatever we publish should look almost the same whether or not any one person is in the data, so nobody can learn much about an individual from it, whatever else they know. ε measures "almost": at ε = 1, even an attacker who knows everyone else can guess a yes-or-no fact about one person at most 73% of the time. We pay for it with noise, which is negligible for large groups and serious for small ones, and every answer spends part of a fixed budget.

**L4. A user asks to be deleted. What has to happen in a data platform?** Find everything that holds their data, through lineage: current tables, older table versions and backups, logs, derived features and aggregates, exports, labels and models. Delete from current tables; purge old versions and backups within the retention policy; recompute derived data; retrain, or use sharded training or a verified unlearning method, for models; and record that the request was fulfilled. All of this has to happen without undue delay.

**L4. What is k-anonymity, and why is it not enough?** A table is k-anonymous when every person shares their combination of quasi-identifiers with at least k − 1 others, usually reached by generalizing or suppressing values. It fails when everyone in a group shares the same sensitive value, when an attacker has background knowledge, when several releases are combined, and when columns nobody listed as quasi-identifiers turn out to identify people. Differential privacy addresses these by limiting what any output reveals, rather than by reshaping the records.

**L5. How would you test whether a model leaks its training data?** Run membership inference: compare the model's confidence or loss on known training records with records it never saw, and report the attack AUC, especially for the records it is surest about. For generative models, also try to extract training text, for example by planting unique canary records before training and checking whether they come back. Treat a large gap between training and test accuracy as a warning. Mitigate with regularization or differentially private training, and repeat the test after any unlearning step.

**L5. What do you check before training on a new dataset?** Where it came from and under what licence or terms; whether there is a lawful basis and whether the training purpose is compatible with the one the data was collected for; what consent was given; who is in it and who is missing; whether it holds personal or sensitive data, and how long it may be kept; how it was labelled and under what conditions for the workers; and whether a datasheet answers these questions. For high-risk systems in the EU, Article 10 of the AI Act turns several of these questions into requirements.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1 | Latanya Sweeney, "Simple demographics often identify people uniquely", Data Privacy Working Paper 3, Carnegie Mellon University (2000) | The study behind the 87% figure, and how linkage works |
| L1 | Philippe Golle, "Revisiting the uniqueness of simple demographics in the US population" (2006) | The same question asked again with better data |
| L1 | Timnit Gebru and colleagues, "Datasheets for datasets", *Communications of the ACM* 64(12), 86–92 (2021) | The questions every dataset should come with |
| L2 | Latanya Sweeney, "k-anonymity: a model for protecting privacy", *International Journal of Uncertainty, Fuzziness and Knowledge-Based Systems* 10(5), 557–570 (2002) | The classic model of protection by generalization, and its limits |
| L3 | Cynthia Dwork, Frank McSherry, Kobbi Nissim and Adam Smith, "Calibrating noise to sensitivity in private data analysis", Theory of Cryptography Conference, LNCS 3876, 265–284 (2006) | The paper that defined differential privacy and the Laplace mechanism |
| L3 | John Abowd and colleagues, "The 2020 Census Disclosure Avoidance System TopDown Algorithm", *Harvard Data Science Review* (2022) | Differential privacy at the scale of a national census |
| L4 | Lucas Bourtoule and colleagues, "Machine unlearning", IEEE Symposium on Security and Privacy (2021) | SISA training, and why forgetting is hard for models |
| L5 | Reza Shokri, Marco Stronati, Congzheng Song and Vitaly Shmatikov, "Membership inference attacks against machine learning models", IEEE Symposium on Security and Privacy (2017) | How models reveal who trained them |
| L5 | Nicholas Carlini and colleagues, "Extracting training data from large language models", USENIX Security Symposium (2021) | Memorization in large language models |
| L5 | Mary L. Gray and Siddharth Suri, *Ghost Work*, Houghton Mifflin Harcourt (2019) | The people who label data and moderate content |
| L5 | Regulation (EU) 2016/679 (GDPR), Articles 5 and 17 and Recital 26; Regulation (EU) 2024/1689 (AI Act), Article 10 | The texts themselves, short enough to read |

---

[Contents](../README.md) · [Part III](README.md) · [← 3.8 Data at scale](08-data-at-scale.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
