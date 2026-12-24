//! The map of a city. A crossing is only a number, and all streets stand in one list.

use crate::dice::Dice;
use std::collections::VecDeque;

pub struct City {
    first: Vec<u32>, // where the streets of each crossing begin in the list below
    goals: Vec<u32>,
}

pub const NOWHERE: u32 = u32::MAX;

impl City {
    /// Every street leads in both directions.
    pub fn new(crossings: usize, streets: &[(u32, u32)]) -> Self {
        let mut first = vec![0; crossings + 1];
        for (a, b) in streets {
            first[*a as usize + 1] += 1;
            first[*b as usize + 1] += 1;
        }
        for place in 1..first.len() {
            first[place] += first[place - 1];
        }
        let (mut next, mut goals) = (first.clone(), vec![0; 2 * streets.len()]);
        for (a, b) in streets {
            for (from, to) in [(*a, *b), (*b, *a)] {
                goals[next[from as usize] as usize] = to;
                next[from as usize] += 1;
            }
        }
        Self { first, goals }
    }

    /// Streets like a chessboard, and some of them are closed: so many of a hundred.
    pub fn chessboard(width: u32, height: u32, closed: usize, dice: &mut Dice) -> Self {
        let mut streets = Vec::new();
        for y in 0..height {
            for x in 0..width {
                let here = y * width + x;
                let right = (x + 1 < width).then_some(here + 1);
                let down = (y + 1 < height).then_some(here + width);
                for there in [right, down].into_iter().flatten() {
                    if dice.below(100) >= closed {
                        streets.push((here, there));
                    }
                }
            }
        }
        Self::new((width * height) as usize, &streets)
    }

    pub fn streets(&self, crossing: u32) -> &[u32] {
        let place = crossing as usize;
        &self.goals[self.first[place] as usize..self.first[place + 1] as usize]
    }

    /// How many streets are between the start and every other crossing?
    pub fn distances(&self, start: u32) -> Vec<u32> {
        let mut distances = vec![NOWHERE; self.first.len() - 1];
        let mut queue = VecDeque::from([start]);
        distances[start as usize] = 0;
        while let Some(here) = queue.pop_front() {
            for &there in self.streets(here) {
                if distances[there as usize] == NOWHERE {
                    distances[there as usize] = distances[here as usize] + 1;
                    queue.push_back(there);
                }
            }
        }
        distances
    }
}
