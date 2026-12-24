//! How long does it take to find one thing among many? Prints nanoseconds for each question.

use std::collections::{BTreeMap, HashMap};
use std::hint::black_box;
use std::time::Instant;
use structures::dice::Dice;
use structures::table::Table;
use structures::tree::Tree;

/// Asks for all of these keys, and returns the time for one of them.
fn measure(keys: &[u64], find: impl Fn(u64) -> Option<u64>) -> f64 {
    let begin = Instant::now();
    for &key in keys {
        assert_eq!(black_box(find(key)), Some(key + 1));
    }
    begin.elapsed().as_secs_f64() * 1e9 / keys.len() as f64
}

fn main() {
    println!("    things one by one    sorted  BTreeMap  our tree   HashMap our table");
    let mut dice = Dice(1);
    for size in [10, 100, 1_000, 10_000, 100_000, 1_000_000, 10_000_000] {
        let things: Vec<(u64, u64)> =
            (0..size).map(|_| dice.number() >> 1).map(|key| (key, key + 1)).collect();
        let questions: Vec<u64> = (0..2_000_000).map(|_| things[dice.below(size)].0).collect();
        print!("{size:10}");
        if size <= 100_000 {
            let some = &questions[..2_000_000.min(1_000_000_000 / size)];
            let find = |key| things.iter().find(|thing| thing.0 == key).map(|thing| thing.1);
            print!("{:11.1}", measure(some, find));
        } else {
            print!("          –");
        }
        let mut sorted = things.clone();
        sorted.sort_unstable();
        let find = |key| {
            let place = sorted.binary_search_by_key(&key, |thing| thing.0).ok()?;
            Some(sorted[place].1)
        };
        print!("{:10.1}", measure(&questions, find));
        drop(sorted);
        let tree: BTreeMap<_, _> = things.iter().copied().collect();
        print!("{:10.1}", measure(&questions, |key| tree.get(&key).copied()));
        drop(tree);
        let mut tree = Tree::<_, _>::default();
        things.iter().for_each(|&(key, value)| _ = tree.insert(key, value));
        print!("{:10.1}", measure(&questions, |key| tree.get(&key).copied()));
        drop(tree);
        let table: HashMap<_, _> = things.iter().copied().collect();
        print!("{:10.1}", measure(&questions, |key| table.get(&key).copied()));
        drop(table);
        let mut table = Table::default();
        things.iter().for_each(|&(key, value)| _ = table.insert(key, value));
        println!("{:10.1}", measure(&questions, |key| table.get(&key).copied()));
    }
}
