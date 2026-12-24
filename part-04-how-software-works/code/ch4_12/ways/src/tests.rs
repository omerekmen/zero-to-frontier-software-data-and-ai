//! Every quick way against a slow one that is certainly right.

use crate::city::City;
use crate::dice::Dice;
use crate::evening::{Ride, before, best, table};
use crate::search::{Landmarks, both_sides, search, seconds_from};
use crate::tour::{Map, always_the_nearest, every_order, improve, network, with_memory};
use crate::typo::{distance, nearest};
use std::collections::HashMap;

#[test]
fn all_searches_find_the_same_way() {
    let mut dice = Dice(1);
    for (width, height) in [(1, 1), (2, 3), (37, 23), (60, 60)] {
        let city = City::new(width, height, &mut dice);
        let landmarks = Landmarks::new(&city);
        for _ in 0..60 {
            let [start, goal] = [0; 2].map(|_| dice.below(city.len()) as u32);
            let right = seconds_from(&city, start)[goal as usize];
            let found = [
                search(&city, start, goal, |_| 0),
                search(&city, start, goal, |here| city.at_least(here, goal)),
                search(&city, start, goal, |here| landmarks.at_least(here, goal)),
                both_sides(&city, start, goal),
            ];
            for way in found {
                assert_eq!(way.map_or(u32::MAX, |way| way.seconds), right);
            }
        }
    }
}

#[test]
fn every_street_again_and_again_agrees() {
    let city = City::new(20, 15, &mut Dice(2));
    let mut known = vec![u32::MAX / 2; city.len()];
    known[33] = 0;
    for _ in 0..city.len() {
        for here in 0..city.len() as u32 {
            for street in city.streets(here) {
                let then = known[here as usize] + street.seconds;
                known[street.goal as usize] = known[street.goal as usize].min(then);
            }
        }
    }
    let quick = seconds_from(&city, 33);
    assert!(quick.iter().zip(&known).all(|(a, b)| a == b || *a == u32::MAX));
}

#[test]
fn an_evening_with_every_selection() {
    let mut dice = Dice(3);
    for _ in 0..200 {
        let mut rides: Vec<Ride> = (0..dice.below(10))
            .map(|_| {
                let start = dice.below(100) as u32;
                Ride { start, end: start + 1 + dice.below(40) as u32, euros: dice.below(50) as u32 }
            })
            .collect();
        rides.sort_by_key(|ride| ride.end);
        let mut right = 0;
        for set in 0..1_usize << rides.len() {
            let chosen = (0..rides.len()).filter(|n| set >> n & 1 == 1).map(|n| rides[n]);
            let (mut free, mut euros, mut possible) = (0, 0, true);
            for ride in chosen {
                possible &= ride.start >= free;
                (free, euros) = (ride.end, euros + ride.euros);
            }
            right = if possible { right.max(euros) } else { right };
        }
        assert_eq!(best(&rides, rides.len(), &mut HashMap::new()), right);
        assert_eq!(table(&rides), right);
        assert!(rides.iter().enumerate().all(|(n, ride)| before(&rides, *ride) <= n));
    }
}

#[test]
fn tours() {
    let mut dice = Dice(4);
    for people in 0..9 {
        for _ in 0..10 {
            let map = Map::new(people, &mut dice);
            let right = every_order(&map, false);
            assert_eq!(every_order(&map, true), right);
            assert_eq!(with_memory(&map), right);
            let mut tour = always_the_nearest(&map);
            let first = map.length(&tour);
            improve(&map, &mut tour);
            assert!(network(&map) <= right && right <= map.length(&tour));
            assert!(map.length(&tour) <= first);
            tour.sort_unstable();
            assert_eq!(tour, (0..=people).collect::<Vec<_>>());
        }
    }
}

/// The three rules of the table as they are, without any memory.
fn slow(a: &[char], b: &[char]) -> u32 {
    match (a, b) {
        ([], rest) | (rest, []) => rest.len() as u32,
        ([x, a_rest @ ..], [y, b_rest @ ..]) => (slow(a_rest, b) + 1)
            .min(slow(a, b_rest) + 1)
            .min(slow(a_rest, b_rest) + u32::from(x != y)),
    }
}

#[test]
fn words() {
    let (mut dice, mut row) = (Dice(5), Vec::new());
    for _ in 0..2_000 {
        let [a, b] = [0; 2].map(|_| {
            (0..dice.below(7)).map(|_| ['a', 'b', 'ç'][dice.below(3)]).collect::<Vec<_>>()
        });
        assert_eq!(distance(&a, &b, &mut row), slow(&a, &b));
    }
    let streets = ["Rua do Ouro", "Rua Augusta", "Rossio"].map(|name| name.chars().collect());
    assert_eq!(nearest("Rua Agosta", &streets), Some((2, 1)));
    assert_eq!(nearest("Rua Agosta", &[]), None);
}
