//! A small machine that looks for counterexamples, and then makes them smaller.

use std::iter::successors;

type Bill = (u32, u32);

/// A bill that breaks the rule, as small as we can make it. `None` if a thousand bills are fine.
pub fn search(rule: impl Fn(u32, u32) -> bool, seed: u64) -> Option<Bill> {
    let broken = |&(cents, people): &Bill| !rule(cents, people);
    let mut dice = Dice(seed);
    let mut bill = (0..1000)
        .map(|_| (dice.up_to(20_000), 1 + dice.up_to(49)))
        .find(broken)?;
    while let Some(next) = smaller(bill).find(broken) {
        bill = next;
    }
    Some(bill)
}

/// First as small as possible, then half of the way, then a quarter, and so on.
fn smaller((cents, people): Bill) -> impl Iterator<Item = Bill> {
    let halves = |all| successors(Some(all), |n| Some(n / 2)).take_while(|&n| n > 0);
    let cheaper = halves(cents).map(move |step| (cents - step, people));
    cheaper.chain(halves(people - 1).map(move |step| (cents, people - step)))
}

/// Random numbers without a package (`SplitMix64`).
struct Dice(u64);

impl Dice {
    fn up_to(&mut self, highest: u32) -> u32 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        u32::try_from((z ^ (z >> 31)) % (u64::from(highest) + 1)).unwrap_or(highest)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_program_of_round_three_is_found_out() {
        let first_pays_the_rest = |cents: u32, people: u32| cents % people <= 1;
        assert_eq!(search(first_pays_the_rest, 5), Some((2, 3)));
    }
}
