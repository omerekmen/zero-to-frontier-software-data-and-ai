//! A stream with a weekly rhythm: every value against the same time in the last eight weeks.
//! One value goes in, one verdict comes out, and the memory never grows.

use std::collections::VecDeque;

/// Numbers in order, with a fast median.
#[derive(Default)]
struct Sorted(Vec<f64>);

impl Sorted {
    fn insert(&mut self, x: f64) {
        self.0.insert(self.0.partition_point(|&y| y < x), x);
    }

    fn remove(&mut self, x: f64) {
        self.0.remove(self.0.partition_point(|&y| y < x));
    }

    fn median(&self) -> f64 {
        let half = self.0.len() / 2;
        if self.0.len().is_multiple_of(2) {
            (self.0[half - 1] + self.0[half]) / 2.0
        } else {
            self.0[half]
        }
    }
}

pub struct Seasonal {
    season: usize,
    steps: usize,
    past: VecDeque<f64>,   // the values of the last eight seasons
    ratios: VecDeque<f64>, // the last few logarithms of value / usual
    sizes: VecDeque<f64>,  // how large their mean was in the last four seasons
    sorted: Sorted,
}

impl Seasonal {
    const SEASONS: usize = 8;

    /// `season` values in one week; the verdict is about the mean of the last `steps`.
    pub fn new(season: usize, steps: usize) -> Self {
        Self {
            season,
            steps,
            past: VecDeque::with_capacity(Self::SEASONS * season + 1),
            ratios: VecDeque::with_capacity(steps + 1),
            sizes: VecDeque::with_capacity(4 * season + 1),
            sorted: Sorted::default(),
        }
    }

    /// How unusual the last few values are, in units of their usual deviation. `None` until
    /// enough of the past is known.
    pub fn push(&mut self, value: f64) -> Option<f64> {
        let mut verdict = None;
        if self.past.len() == Self::SEASONS * self.season {
            let mut same: [f64; Self::SEASONS] =
                std::array::from_fn(|week| self.past[week * self.season]);
            same.sort_unstable_by(f64::total_cmp);
            let usual = (same[3] + same[4]) / 2.0;
            self.ratios.push_back((value / usual).ln());
            if self.ratios.len() > self.steps {
                self.ratios.pop_front();
            }
            if self.ratios.len() == self.steps {
                let mean = self.ratios.iter().sum::<f64>() / self.steps as f64;
                if self.sizes.len() >= self.season {
                    verdict = Some(mean / (1.4826 * self.sorted.median()));
                }
                self.remember(mean.abs());
            }
            self.past.pop_front();
        }
        self.past.push_back(value);
        verdict
    }

    fn remember(&mut self, size: f64) {
        self.sizes.push_back(size);
        self.sorted.insert(size);
        if self.sizes.len() > 4 * self.season
            && let Some(old) = self.sizes.pop_front()
        {
            self.sorted.remove(old);
        }
    }
}

/// Alarms with at most `gap` steps between them belong together: (first, last, how many).
pub fn incidents(alarms: impl Iterator<Item = usize>, gap: usize) -> Vec<(usize, usize, usize)> {
    let mut found: Vec<(usize, usize, usize)> = Vec::new();
    for place in alarms {
        match found.last_mut() {
            Some((_, last, count)) if place - *last <= gap => {
                *last = place;
                *count += 1;
            }
            _ => found.push((place, place, 1)),
        }
    }
    found
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::random::Random;

    #[test]
    fn a_missing_hour_stands_out() {
        let mut random = Random::new(5);
        let mut detector = Seasonal::new(24, 1);
        let mut verdicts = Vec::new();
        for hour in 0..24 * 30 {
            let usual = 100.0 + 50.0 * (hour as f64 / 24.0 * std::f64::consts::TAU).sin();
            let value = if hour == 600 { 0.5 * usual } else { usual };
            verdicts.push(detector.push(value * (1.0 + 0.1 * f64::from(random.uniform()))));
        }
        assert!(verdicts[..24 * 9].iter().all(Option::is_none));
        let alarms = verdicts.iter().enumerate().filter(|(_, z)| z.is_some_and(|z| z.abs() > 8.0));
        assert_eq!(alarms.map(|(hour, _)| hour).collect::<Vec<_>>(), [600]);
    }

    #[test]
    fn neighbours_become_one_incident() {
        let found = incidents([3, 4, 9, 30, 31].into_iter(), 5);
        assert_eq!(found, [(3, 9, 3), (30, 31, 2)]);
    }

    #[test]
    fn median_after_removal() {
        let mut sorted = Sorted::default();
        for x in [5.0, 1.0, 3.0, 9.0] {
            sorted.insert(x);
        }
        assert_eq!(sorted.median(), 4.0);
        sorted.remove(9.0);
        assert_eq!(sorted.median(), 3.0);
    }
}
