//! A large city. Every crossing is a number, and all streets stand in one list.

use crate::dice::Dice;

#[derive(Clone, Copy)]
pub struct Street {
    pub goal: u32,
    pub seconds: u32,
}

pub struct City {
    width: u32,
    first: Vec<u32>, // where the streets of each crossing begin in the list below
    streets: Vec<Street>,
}

/// Nobody drives 100 metres in less time: this is 60 kilometres per hour.
pub const QUICKEST: u32 = 6;

impl City {
    /// Every hundred metres there is a crossing, and every tenth street is a wide one.
    /// One street of ten is closed.
    pub fn new(width: u32, height: u32, dice: &mut Dice) -> Self {
        let mut streets = Vec::new();
        for y in 0..height {
            for x in 0..width {
                let here = y * width + x;
                let right = (x + 1 < width).then_some((here + 1, y % 10 == 0));
                let down = (y + 1 < height).then_some((here + width, x % 10 == 0));
                for (there, wide) in [right, down].into_iter().flatten() {
                    let seconds =
                        QUICKEST + if wide { dice.below(4) } else { 6 + dice.below(25) } as u32;
                    if wide || dice.below(10) > 0 {
                        streets.push((here, there, seconds));
                    }
                }
            }
        }
        let mut first = vec![0; (width * height) as usize + 1];
        for (a, b, _) in &streets {
            first[*a as usize + 1] += 1;
            first[*b as usize + 1] += 1;
        }
        for place in 1..first.len() {
            first[place] += first[place - 1];
        }
        let mut next = first.clone();
        let mut sorted = vec![Street { goal: 0, seconds: 0 }; 2 * streets.len()];
        for (a, b, seconds) in streets {
            for (from, goal) in [(a, b), (b, a)] {
                sorted[next[from as usize] as usize] = Street { goal, seconds };
                next[from as usize] += 1;
            }
        }
        Self { width, first, streets: sorted }
    }

    pub fn len(&self) -> usize {
        self.first.len() - 1
    }

    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }

    pub fn streets(&self, crossing: u32) -> &[Street] {
        let place = crossing as usize;
        &self.streets[self.first[place] as usize..self.first[place + 1] as usize]
    }

    /// Even on the widest streets, the way cannot be quicker than this.
    pub fn at_least(&self, from: u32, goal: u32) -> u32 {
        let (x, y) = (from % self.width, from / self.width);
        QUICKEST * (x.abs_diff(goal % self.width) + y.abs_diff(goal / self.width))
    }
}
