//! How quickly does a router find the right entry among a million?

use postcards::routes::{BigTable, Entry, Tree, mask, one_by_one};
use postcards::world::Dice;
use std::hint::black_box;
use std::time::Instant;

const ENTRIES: usize = 1_000_000;

/// The lengths are mixed as in the real internet: 84 percent have 22 to 24 bits.
fn length(dice: &mut Dice) -> u8 {
    match dice.number() % 100 {
        0..62 => 24,
        62..73 => 23,
        73..84 => 22,
        84..99 => 16 + (dice.number() % 6) as u8,
        _ => 9 + (dice.number() % 7) as u8,
    }
}

/// The best of five attempts, because other programs also use the memory now and then.
fn measure(name: &str, addresses: &[u32], megabytes: f64, find: impl Fn(u32) -> Option<u16>) {
    let attempt = |_| {
        let start = Instant::now();
        for address in addresses {
            black_box(find(black_box(*address)));
        }
        start.elapsed().as_nanos() as f64 / addresses.len() as f64
    };
    let ns = (0..5).map(attempt).fold(f64::INFINITY, f64::min);
    println!("{name:12}{ns:12.1} ns{megabytes:8.0} MB");
}

fn main() {
    let mut dice = Dice(46);
    let entries: Vec<Entry> = (0..ENTRIES)
        .map(|goal| {
            let length = length(&mut dice);
            let network = dice.number() as u32 & mask(length);
            Entry { network, length, goal: (goal % 100) as u16 }
        })
        .collect();
    let addresses: Vec<u32> = (0..2_000_000).map(|_| dice.number() as u32).collect();
    let size = |bytes: usize| bytes as f64 / 1e6;
    let list = size(size_of_val(&entries[..]));
    measure("one by one", &addresses[..200], list, |a| one_by_one(&entries, a));
    let tree = Tree::new(&entries);
    measure("tree", &addresses, size(tree.bytes()), |a| tree.look_up(a));
    let table = BigTable::new(&entries);
    measure("big table", &addresses, size(table.bytes()), |a| table.look_up(a));
}
