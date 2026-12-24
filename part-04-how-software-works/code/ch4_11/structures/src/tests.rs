//! Our structures against those of the standard library: the same orders, the same answers.

use crate::dice::Dice;
use crate::graph::{City, NOWHERE};
use crate::table::Table;
use crate::tree::Tree;
use crate::{sort, sort::insertion};
use std::collections::{BTreeMap, HashMap};
use std::hash::{BuildHasherDefault, Hasher};
use std::rc::Rc;

/// The worst hash of all: every key gets the same number.
#[derive(Default)]
struct Same;

impl Hasher for Same {
    fn write(&mut self, _: &[u8]) {}
    fn finish(&self) -> u64 {
        7
    }
}

fn play<S: std::hash::BuildHasher>(mut ours: Table<String, u64, S>, keys: usize, rounds: usize) {
    let (mut theirs, mut dice) = (HashMap::new(), Dice(1));
    for round in 0..rounds {
        let (key, value) = (format!("ride {}", dice.below(keys)), dice.number());
        match dice.below(4) {
            // In some hours, more things come in, and in others more are taken away.
            0 => assert_eq!(ours.get(key.as_str()), theirs.get(&key)),
            kind if (kind == 1) == (round / 5_000 % 2 == 0) => {
                assert_eq!(ours.remove(key.as_str()), theirs.remove(&key));
            }
            _ => assert_eq!(ours.insert(key.clone(), value), theirs.insert(key, value)),
        }
        assert_eq!(ours.len(), theirs.len());
    }
    let (mut ours, mut theirs): (Vec<_>, Vec<_>) = (ours.iter().collect(), theirs.iter().collect());
    ours.sort();
    theirs.sort();
    assert_eq!(ours, theirs);
}

#[test]
fn our_table_answers_like_the_real_one() {
    for keys in [5, 100, 3_000] {
        play(Table::default(), keys, 60_000);
    }
}

#[test]
fn it_is_slow_but_right_if_all_numbers_are_equal() {
    play(Table::with_state(BuildHasherDefault::<Same>::default()), 200, 20_000);
}

#[test]
fn nothing_is_forgotten_and_nothing_is_thrown_away_twice() {
    let thing = Rc::new(());
    let mut table = Table::default();
    for number in 0..1_000 {
        table.insert(number, Rc::clone(&thing));
    }
    for number in 0..400 {
        table.remove(&number);
    }
    table.insert(999, Rc::clone(&thing)); // takes the place of an old one
    assert_eq!(Rc::strong_count(&thing), 601);
    drop(table);
    assert_eq!(Rc::strong_count(&thing), 1);
}

fn grow<const MOST: usize>(numbers: impl Iterator<Item = u64>) {
    let (mut ours, mut theirs) = (Tree::<u64, u64, MOST>::default(), BTreeMap::new());
    for number in numbers {
        assert_eq!(ours.insert(number, number + 1), theirs.insert(number, number + 1));
        assert_eq!(ours.len(), theirs.len());
    }
    for (first, last) in [(0, u64::MAX), (10, 20), (333, 2_000), (5_000, 5_000)] {
        let mut found = Vec::new();
        ours.between(&first, &last, &mut |key, value| found.push((key, value)));
        assert_eq!(found, theirs.range(first..=last).collect::<Vec<_>>());
    }
    for number in 0..6_000 {
        assert_eq!(ours.get(&number), theirs.get(&number));
    }
}

#[test]
fn our_tree_answers_like_the_real_one() {
    let mut dice = Dice(2);
    grow::<2>((0..8_000).map(|_| dice.below(5_500) as u64));
    grow::<3>(0..5_500);
    grow::<11>((0..5_500).rev());
    grow::<64>((0..8_000).map(|_| dice.below(5_500) as u64));
}

#[test]
fn even_sorted_numbers_make_a_low_tree() {
    let mut tree = Tree::<_, _, 11>::default();
    for number in 0..100_000 {
        tree.insert(number, ());
    }
    assert!(tree.depth() <= 7, "{}", tree.depth()); // each step multiplies by six at least
}

#[test]
fn everybody_sorts_in_the_same_way() {
    let mut dice = Dice(3);
    for size in [0, 1, 2, 3, 15, 16, 17, 100, 1_000] {
        for different in [1, 3, 1_000_000] {
            let numbers: Vec<_> = (0..size).map(|_| dice.below(different)).collect();
            let mut right = numbers.clone();
            right.sort_unstable();
            for ours in [insertion, sort::merge, sort::quick] {
                let mut numbers = numbers.clone();
                ours(&mut numbers);
                assert_eq!(numbers, right);
            }
            let mut short: Vec<_> = numbers.iter().map(|&number| number as u16).collect();
            let mut right = short.clone();
            right.sort_unstable();
            sort::counting(&mut short);
            assert_eq!(short, right);
        }
    }
}

#[test]
fn the_wave_reaches_every_crossing_on_the_shortest_way() {
    // 0 - 1 - 2 - 3, a second way 0 - 4 - 3, and 5 alone
    let city = City::new(6, &[(0, 1), (1, 2), (2, 3), (0, 4), (4, 3)]);
    assert_eq!(city.distances(0), [0, 1, 2, 2, 1, NOWHERE]);
    let open = City::chessboard(30, 20, 0, &mut Dice(1));
    assert_eq!(open.distances(0)[29 + 19 * 30], 29 + 19);
}
