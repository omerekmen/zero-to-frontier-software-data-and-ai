//! Four ways to find the quickest way.

use crate::city::City;
use std::cmp::Reverse;
use std::collections::BinaryHeap;

const NEVER: u32 = u32::MAX;

pub struct Found {
    pub seconds: u32,
    pub looked_at: Vec<u32>, // these crossings, one after the other
}

/// Always goes on where the whole way promises to be the quickest: the seconds until here,
/// and at least so many more. If `rest` always says 0, this is the search of Dijkstra.
pub fn search(city: &City, start: u32, goal: u32, rest: impl Fn(u32) -> u32) -> Option<Found> {
    let (mut known, mut looked_at) = (vec![NEVER; city.len()], Vec::new());
    let mut waiting = BinaryHeap::from([Reverse((rest(start), 0, start))]);
    known[start as usize] = 0;
    while let Some(Reverse((_, now, here))) = waiting.pop() {
        if now > known[here as usize] {
            continue; // an old note
        }
        looked_at.push(here);
        if here == goal {
            return Some(Found { seconds: now, looked_at });
        }
        for street in city.streets(here) {
            let (there, then) = (street.goal, now + street.seconds);
            if then < known[there as usize] {
                known[there as usize] = then;
                waiting.push(Reverse((then.saturating_add(rest(there)), then, there)));
            }
        }
    }
    None
}

/// Two waves, one from Ben and one from Ana. They may stop when both together have come
/// further than the best way over a crossing that both of them know.
pub fn both_sides(city: &City, start: u32, goal: u32) -> Option<Found> {
    let mut known = [vec![NEVER; city.len()], vec![NEVER; city.len()]];
    let mut waiting = [start, goal].map(|place| BinaryHeap::from([Reverse((0_u32, place))]));
    (known[0][start as usize], known[1][goal as usize]) = (0, 0);
    let (mut best, mut looked_at) = (if start == goal { 0 } else { NEVER }, Vec::new());
    while let (Some(Reverse((a, _))), Some(Reverse((b, _)))) =
        (waiting[0].peek(), waiting[1].peek())
    {
        if a.saturating_add(*b) >= best {
            break;
        }
        let side = usize::from(b < a);
        let Some(Reverse((now, here))) = waiting[side].pop() else { break };
        if now > known[side][here as usize] {
            continue;
        }
        looked_at.push(here);
        for street in city.streets(here) {
            let (there, then) = (street.goal as usize, now + street.seconds);
            if then < known[side][there] {
                known[side][there] = then;
                waiting[side].push(Reverse((then, street.goal)));
                best = best.min(then.saturating_add(known[1 - side][there]));
            }
        }
    }
    (best != NEVER).then_some(Found { seconds: best, looked_at })
}

/// How many seconds is every crossing away from the start?
pub fn seconds_from(city: &City, start: u32) -> Vec<u32> {
    let mut known = vec![NEVER; city.len()];
    let mut waiting = BinaryHeap::from([Reverse((0, start))]);
    known[start as usize] = 0;
    while let Some(Reverse((now, here))) = waiting.pop() {
        if now > known[here as usize] {
            continue;
        }
        for street in city.streets(here) {
            let then = now + street.seconds;
            if then < known[street.goal as usize] {
                known[street.goal as usize] = then;
                waiting.push(Reverse((then, street.goal)));
            }
        }
    }
    known
}

const NUMBER: usize = 16;

/// Sixteen famous places. From each of them, we have measured the way to everywhere.
pub struct Landmarks {
    far: Vec<[u32; NUMBER]>, // for each crossing
}

impl Landmarks {
    /// The first one is far away from the middle, and every further one from all before.
    pub fn new(city: &City) -> Self {
        let mut far = vec![[NEVER; NUMBER]; city.len()];
        let mut nearest = seconds_from(city, city.len() as u32 / 2);
        for number in 0..NUMBER {
            let reachable = (0..city.len()).filter(|place| nearest[*place] != NEVER);
            let place = reachable.max_by_key(|place| nearest[*place]).unwrap_or(0);
            let seconds = seconds_from(city, place as u32);
            if number == 0 {
                nearest.clone_from(&seconds);
            }
            for ((row, near), second) in far.iter_mut().zip(&mut nearest).zip(seconds) {
                row[number] = second;
                *near = (*near).min(second);
            }
        }
        Self { far }
    }

    /// The tower is 20 minutes away from here, and 50 minutes from the goal. Then the goal is
    /// at least 30 minutes away. Otherwise it could reach the tower over us in less than 50.
    pub fn at_least(&self, from: u32, goal: u32) -> u32 {
        let (here, there) = (&self.far[from as usize], &self.far[goal as usize]);
        here.iter().zip(there).map(|(a, b)| a.abs_diff(*b)).fold(0, u32::max)
    }
}
