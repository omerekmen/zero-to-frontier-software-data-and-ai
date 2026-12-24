//! Five structures with one million numbers each. What do the four most common wishes cost?
//! Prints the time for one of them.

use std::cmp::Reverse;
use std::collections::{BTreeSet, BinaryHeap, HashSet};
use std::hint::black_box;
use std::time::Instant;
use structures::dice::Dice;

const SIZE: usize = 1_000_000;

/// Repeats a wish, and returns the time for one of them as a text.
fn time(repeats: usize, mut wish: impl FnMut(usize)) -> String {
    let begin = Instant::now();
    (0..repeats).for_each(&mut wish);
    let ns = begin.elapsed().as_secs_f64() * 1e9 / repeats as f64;
    match ns {
        1_000_000.0.. => format!("{:.1} ms", ns / 1e6),
        10_000.0.. => format!("{:.0} µs", ns / 1e3),
        1_000.0.. => format!("{:.1} µs", ns / 1e3),
        _ => format!("{ns:.0} ns"),
    }
}

fn row(name: &str, cells: [String; 4]) {
    println!("{name:12}{}", cells.map(|cell| format!("{cell:>14}")).concat());
}

fn main() {
    let mut dice = Dice(1);
    let old: Vec<u64> = (0..SIZE).map(|_| dice.number()).collect();
    let new: Vec<u64> = (0..100_000).map(|_| dice.number()).collect();
    let large = old.iter().copied().filter(|&number| number > u64::MAX / 100); // these stay
    let mut asked: Vec<u64> = large.collect();
    dice.shuffle(&mut asked);
    asked.truncate(100_000);
    let few = 200;
    println!("                  put it in       find it  the smallest   all in order");

    let mut list = old.clone();
    list.reserve(new.len());
    let put = time(new.len(), |n| list.push(new[n]));
    let find = time(few, |n| assert!(black_box(list.contains(&asked[n]))));
    let first = time(few, |_| {
        let place = (0..list.len()).min_by_key(|&place| list[place]).unwrap();
        black_box(list.swap_remove(place));
    });
    row("Vec", [put, find, first, time(1, |_| list.sort())]);

    list.sort_by_key(|&number| Reverse(number)); // the smallest one stands at the end
    let put = time(few, |n| {
        let place = list.partition_point(|&number| number > new[n]);
        list.insert(place, new[n]);
    });
    let find = time(asked.len(), |n| {
        assert!(black_box(list.binary_search_by_key(&Reverse(asked[n]), |&x| Reverse(x))).is_ok());
    });
    let first = time(few, |_| _ = black_box(list.pop()));
    let all = time(1, |_| _ = black_box(list.iter().rev().fold(0, |sum, x| x ^ sum)));
    row("sorted Vec", [put, find, first, all]);

    let mut tree: BTreeSet<u64> = old.iter().copied().collect();
    let put = time(new.len(), |n| assert!(tree.insert(new[n])));
    let find = time(asked.len(), |n| assert!(black_box(tree.contains(&asked[n]))));
    let first = time(new.len(), |_| _ = black_box(tree.pop_first()));
    let all = time(1, |_| _ = black_box(tree.iter().fold(0, |sum, x| x ^ sum)));
    row("BTreeSet", [put, find, first, all]);

    let mut table: HashSet<u64> = old.iter().copied().collect();
    let put = time(new.len(), |n| assert!(table.insert(new[n])));
    let find = time(asked.len(), |n| assert!(black_box(table.contains(&asked[n]))));
    let first = time(few, |_| {
        let smallest = *table.iter().min().unwrap();
        table.remove(&smallest);
    });
    let all = time(1, |_| {
        let mut numbers: Vec<u64> = table.iter().copied().collect();
        numbers.sort_unstable();
        black_box(numbers);
    });
    row("HashSet", [put, find, first, all]);

    let mut heap: BinaryHeap<_> = old.iter().copied().map(Reverse).collect();
    let put = time(new.len(), |n| heap.push(Reverse(new[n])));
    let find = time(few, |n| assert!(black_box(heap.iter().any(|x| x.0 == asked[n]))));
    let first = time(new.len(), |_| _ = black_box(heap.pop()));
    row("BinaryHeap", [put, find, first, time(1, |_| while black_box(heap.pop()).is_some() {})]);
}
