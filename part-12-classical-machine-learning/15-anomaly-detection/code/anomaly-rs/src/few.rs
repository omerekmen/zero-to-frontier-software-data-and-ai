//! A stranger knows nobody: how far is it to the nearest of eight random rows?

use crate::{parallel, random::Random, rows::Rows};

/// The rows of one draw. Eight 32-bit numbers fill one 256-bit register.
pub const ROWS: usize = 8;

/// The mean distance to the nearest known row over many draws of eight.
pub fn score(known: &Rows, new: &Rows, draws: usize, seed: u64, threads: usize) -> Vec<f32> {
    let mut random = Random::new(seed);
    // One draw lies on its side: [column][row], so that one column of all eight is together.
    let mut sides: Vec<[f32; ROWS]> = Vec::with_capacity(draws * known.width);
    for _ in 0..draws {
        let picked = random.choose(ROWS, known.len());
        for j in 0..known.width {
            sides.push(std::array::from_fn(|k| known.row(picked[k])[j]));
        }
    }
    parallel::collect(new.len(), threads, |range| {
        range
            .map(|i| {
                let nearest = sides.chunks_exact(new.width).map(|side| nearest(side, new.row(i)));
                nearest.sum::<f32>() / draws as f32
            })
            .collect()
    })
}

/// The distance from a row to the nearest of the eight.
fn nearest(side: &[[f32; ROWS]], row: &[f32]) -> f32 {
    let mut squared = [0.0; ROWS];
    for (column, &x) in side.iter().zip(row) {
        for (sum, &known) in squared.iter_mut().zip(column) {
            let gap = x - known;
            *sum = gap.mul_add(gap, *sum);
        }
    }
    squared.into_iter().fold(f32::INFINITY, f32::min).sqrt()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn nearest_of_eight() {
        let side =
            [[0.0, 3.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0], [0.0, 4.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0]];
        assert_eq!(nearest(&side, &[3.0, 5.0]), 1.0);
        assert_eq!(nearest(&side, &[0.0, -2.0]), 2.0);
    }

    #[test]
    fn a_far_row_is_the_strangest_with_any_number_of_threads() {
        let mut random = Random::new(1);
        let known = Rows::new(3, (0..900).map(|_| random.uniform()).collect());
        let mut new = known.clone();
        new.values[30..33].copy_from_slice(&[5.0, 5.0, 5.0]);
        let one = score(&known, &new, 50, 7, 1);
        assert_eq!(one, score(&known, &new, 50, 7, 3));
        let strangest = (0..new.len()).max_by(|&a, &b| one[a].total_cmp(&one[b]));
        assert_eq!(strangest, Some(10));
    }
}
