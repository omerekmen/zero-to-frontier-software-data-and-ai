//! What is known, what is hidden, and how good the lists of a model are.

use crate::data::{Ratings, Table};
use crate::lists::quality;

/// Random numbers that are the same in every run (xorshift).
pub struct Random(u64);

impl Random {
    pub fn new(seed: u64) -> Self {
        Self(seed | 1)
    }

    /// Between 0 and 1.
    pub fn uniform(&mut self) -> f32 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        (self.0 >> 40) as f32 / (1u64 << 24) as f32
    }
}

pub struct Trial {
    pub seen: Table,
    /// The hidden books that got four or five stars.
    pub liked: Table,
    /// Readers with five known books and a liked one among the hidden.
    pub readers: Vec<usize>,
}

impl Trial {
    fn new(known: &Ratings, hidden: &Ratings) -> Self {
        let (seen, liked) = (known.table(1), hidden.table(4));
        let ready = |&u: &usize| seen.row(u).len() >= 5 && !liked.row(u).is_empty();
        let readers = (0..seen.height()).filter(ready).collect();
        Self {
            seen,
            liked,
            readers,
        }
    }

    /// Hides every rating with a probability of 10%.
    pub fn at_random(all: &Ratings) -> Self {
        let mut random = Random::new(0x1234_5678_9ABC_DEF1);
        let hide: Vec<bool> = (0..all.len()).map(|_| random.uniform() < 0.1).collect();
        Self::new(&all.pick(|i| !hide[i]), &all.pick(|i| hide[i]))
    }

    /// Hides everything after one moment.
    pub fn after(all: &Ratings, moment: f64) -> Self {
        Self::new(&all.part(0.0, moment), &all.part(moment, 1.0))
    }

    /// The mean NDCG of lists of ten.
    pub fn quality(&self, threads: usize, score: impl Fn(usize, &mut [f32]) + Sync) -> f64 {
        quality(&self.seen, &self.liked, &self.readers, threads, score)
    }
}
