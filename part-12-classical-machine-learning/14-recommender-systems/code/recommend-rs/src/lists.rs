//! Lists of the best books, and what they are worth.

use crate::data::Table;
use crate::parallel::blocks;

/// Collects the entries with the highest scores while they come in.
pub struct Best {
    length: usize,
    entries: Vec<(f32, u32)>,
    /// Scores below this one cannot enter the list any more.
    pub least: f32,
}

impl Best {
    pub fn new(length: usize) -> Self {
        Self {
            length,
            entries: Vec::with_capacity(2 * length),
            least: f32::NEG_INFINITY,
        }
    }

    pub fn push(&mut self, score: f32, book: u32) {
        if score > self.least {
            self.entries.push((score, book));
            if self.entries.len() == 2 * self.length {
                self.shorten();
            }
        }
    }

    fn shorten(&mut self) {
        let last = self.length - 1;
        let (_, least, _) = self
            .entries
            .select_nth_unstable_by(last, |a, b| b.0.total_cmp(&a.0));
        self.least = least.0;
        self.entries.truncate(self.length);
    }

    /// The best books, the best one first.
    pub fn finish(mut self) -> Vec<u32> {
        self.entries.sort_unstable_by(|a, b| b.0.total_cmp(&a.0));
        self.entries
            .iter()
            .take(self.length)
            .map(|&(_, book)| book)
            .collect()
    }
}

/// The best books that the reader does not know. `known` is in increasing order.
pub fn best(scores: &[f32], known: &[u32], length: usize) -> Vec<u32> {
    let mut list = Best::new(length);
    let mut known = known.iter().peekable();
    for (book, &score) in scores.iter().enumerate() {
        if known.next_if(|&&next| next as usize == book).is_none() {
            list.push(score, book as u32);
        }
    }
    list.finish()
}

/// Hits, worth less at every further place, in units of the best possible list.
pub fn ndcg(list: &[u32], liked: &[u32]) -> f64 {
    let gain = |place: usize| 1.0 / (place as f64 + 2.0).log2();
    let places = list.iter().enumerate();
    let hits = places.filter(|(_, book)| liked.binary_search(book).is_ok());
    let ideal: f64 = (0..list.len().min(liked.len())).map(gain).sum();
    hits.map(|(place, _)| gain(place)).sum::<f64>() / ideal
}

/// The mean NDCG of lists of ten for many readers, on several threads.
pub fn quality(
    seen: &Table,
    liked: &Table,
    readers: &[usize],
    threads: usize,
    score: impl Fn(usize, &mut [f32]) + Sync,
) -> f64 {
    let mut results = vec![0.0; readers.len()];
    blocks(&mut results, 1, 64, threads, |first, part| {
        let mut scores = vec![0.0; seen.width];
        for (i, result) in part.iter_mut().enumerate() {
            let reader = readers[first + i];
            score(reader, &mut scores);
            let list = best(&scores, seen.row(reader), 10);
            *result = ndcg(&list, liked.row(reader));
        }
    });
    results.iter().sum::<f64>() / results.len() as f64
}
