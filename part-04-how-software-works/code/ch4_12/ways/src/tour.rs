//! Ben brings lost things back to their owners. In which order should he visit them?

use crate::dice::Dice;

/// Place 0 is the office. Ben starts there, and returns to it.
pub struct Map {
    far: Vec<Vec<u32>>, // metres from each place to each other one
}

impl Map {
    /// So many people, somewhere in a city of 10 by 10 kilometres.
    pub fn new(people: usize, dice: &mut Dice) -> Self {
        let places: Vec<(f64, f64)> =
            (0..=people).map(|_| (dice.below(10_000) as f64, dice.below(10_000) as f64)).collect();
        let row = |a: &(f64, f64)| {
            places.iter().map(|b| (a.0 - b.0).hypot(a.1 - b.1).round() as u32).collect()
        };
        Self { far: places.iter().map(row).collect() }
    }

    pub fn length(&self, tour: &[usize]) -> u32 {
        let back = tour.iter().skip(1).chain(tour.first());
        tour.iter().zip(back).map(|(a, b)| self.far[*a][*b]).sum()
    }
}

/// Every order of all people. With `early`, Ben turns around as soon as his way is
/// already longer than the best tour that he knows.
pub fn every_order(map: &Map, early: bool) -> u32 {
    fn go_on(map: &Map, here: usize, way: u32, left: &mut Vec<usize>, best: &mut u32, early: bool) {
        if early && way >= *best {
            return;
        }
        if left.is_empty() {
            *best = (*best).min(way + map.far[here][0]);
        }
        for place in 0..left.len() {
            let there = left.swap_remove(place);
            go_on(map, there, way + map.far[here][there], left, best, early);
            left.push(there); // everything is again as it was before
            let end = left.len() - 1;
            left.swap(place, end);
        }
    }
    let (mut left, mut best) = ((1..map.far.len()).collect(), u32::MAX);
    go_on(map, 0, 0, &mut left, &mut best, early);
    best
}

/// For every set of people, and every last one of them: the shortest way that visits
/// exactly these people. A set is a number, and its bits say who belongs to it.
pub fn with_memory(map: &Map) -> u32 {
    let people = map.far.len() - 1;
    let mut best = vec![u32::MAX; people << people];
    for person in 0..people {
        best[(people << person) + person] = map.far[0][person + 1];
    }
    for set in 1..1_usize << people {
        for last in 0..people {
            let way = best[set * people + last];
            if way == u32::MAX {
                continue; // nobody is last in a set without him
            }
            for next in (0..people).filter(|next| set >> next & 1 == 0) {
                let more = &mut best[(set | 1 << next) * people + next];
                *more = (*more).min(way + map.far[last + 1][next + 1]);
            }
        }
    }
    let all = &best[best.len() - people..];
    all.iter().zip(&map.far[1..]).map(|(way, far)| way + far[0]).min().unwrap_or(0)
}

/// From every place to the nearest one that Ben has not visited yet.
pub fn always_the_nearest(map: &Map) -> Vec<usize> {
    let (mut tour, mut left): (_, Vec<usize>) = (vec![0], (1..map.far.len()).collect());
    let mut here = 0;
    while let Some(place) = (0..left.len()).min_by_key(|place| map.far[here][left[*place]]) {
        here = left.swap_remove(place);
        tour.push(here);
    }
    tour
}

/// Turns a part of the tour around, as long as this makes it shorter.
pub fn improve(map: &Map, tour: &mut [usize]) {
    let n = tour.len();
    let mut better = true;
    while better {
        better = false;
        for i in 0..n.saturating_sub(2) {
            for j in i + 2..n {
                let (a, b, c, d) = (tour[i], tour[i + 1], tour[j], tour[(j + 1) % n]);
                if map.far[a][c] + map.far[b][d] < map.far[a][b] + map.far[c][d] {
                    tour[i + 1..=j].reverse();
                    better = true;
                }
            }
        }
    }
}

/// The shortest network of streets that connects all places. No tour can be shorter.
pub fn network(map: &Map) -> u32 {
    let mut left: Vec<usize> = (1..map.far.len()).collect();
    let mut nearest = map.far[0].clone(); // how far is each place from the network?
    let mut sum = 0;
    while let Some(place) = (0..left.len()).min_by_key(|place| nearest[left[*place]]) {
        let new = left.swap_remove(place);
        sum += nearest[new];
        for other in &left {
            nearest[*other] = nearest[*other].min(map.far[new][*other]);
        }
    }
    sum
}
