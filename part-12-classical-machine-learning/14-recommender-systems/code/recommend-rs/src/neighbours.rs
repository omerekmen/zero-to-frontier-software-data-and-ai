//! Books that are read by the same people.

use crate::data::Table;
use crate::lists::Best;
use crate::parallel::blocks;

/// For every known book, the books that count it among their closest ones, and how close it is.
pub struct Neighbours {
    adds: Vec<Vec<(u32, f32)>>,
}

impl Neighbours {
    /// Counts common readers with one array of counters per thread, and keeps the closest books.
    pub fn fit(seen: &Table, keep: usize, threads: usize) -> Self {
        let turned = seen.turned();
        let books = seen.width;
        let mut closest = vec![(u32::MAX, 0.0f32); books * keep];
        blocks(&mut closest, keep, 16, threads, |first, part| {
            let mut common = vec![0u32; books];
            for (i, places) in part.chunks_exact_mut(keep).enumerate() {
                let book = first + i;
                common.fill(0);
                for &reader in turned.row(book) {
                    for &other in seen.row(reader as usize) {
                        common[other as usize] += 1;
                    }
                }
                common[book] = 0;
                let size = |b: usize| turned.row(b).len().max(1) as f32;
                let cosine = |b: usize| common[b] as f32 / (size(b) * size(book)).sqrt();
                let mut list = Best::new(keep);
                (0..books).for_each(|b| list.push(cosine(b), b as u32));
                for (place, other) in places.iter_mut().zip(list.finish()) {
                    *place = (other, cosine(other as usize));
                }
            }
        });
        let mut adds = vec![Vec::new(); books];
        for (book, places) in closest.chunks_exact(keep).enumerate() {
            for &(other, cosine) in places.iter().filter(|(_, cosine)| *cosine > 0.0) {
                adds[other as usize].push((book as u32, cosine));
            }
        }
        Self { adds }
    }

    /// The scores of all books for a reader who knows some of them.
    pub fn scores(&self, known: &[u32], scores: &mut [f32]) {
        scores.fill(0.0);
        for &book in known {
            for &(other, cosine) in &self.adds[book as usize] {
                scores[other as usize] += cosine;
            }
        }
    }
}
