//! Five million small rows say where the cars are. What does it cost to write them, and to read them again?
//!
//!     cargo run --release --example trails
//!
//! A row has 28 bytes: the car, the moment, two numbers for the place, and the speed.

use sorted::{Plan, Sorted};
use std::error::Error;
use std::time::Instant;
use visits::{Dice, Folder, each};

const ROWS: u64 = 5_000_000;

/// First the car, and then the moment. So everything about one car stands together, and in its order.
fn key(car: u32, at: u64) -> [u8; 12] {
    let mut key = [0; 12];
    key[..4].copy_from_slice(&car.to_be_bytes());
    key[4..].copy_from_slice(&at.to_be_bytes());
    key
}

fn main() -> Result<(), Box<dyn Error>> {
    println!(
        "{:34}{:>9}{:>9}{:>9}{:>9}{:>12}",
        "bytes for each new row of 28", "log", "first", "again", "all", "rows/second"
    );
    let mut dice = Dice(67);
    // Either a thousand cars speak in turns, or each row comes from any of a million phones.
    for (name, cars) in
        [("a thousand cars in turns", 1_000), ("any of a million phones", 1_000_000)]
    {
        let folder = Folder::new("trails")?;
        let mut shelf =
            Sorted::new(folder.path().to_owned(), Plan { room: 8 << 20, ..Plan::default() })?;
        let begin = Instant::now();
        for n in 0..ROWS {
            let car = if cars == 1_000 { n % cars } else { dice.below(cars) };
            let mut value = [0; 16];
            value[..8].copy_from_slice(&dice.below(u64::MAX).to_le_bytes());
            shelf.put(&key(car as u32, 10 * (n / 1_000)), &value)?;
        }
        shelf.flush()?;
        let costs = shelf.costs();
        let one = |bytes: u64| bytes as f64 / ROWS as f64;
        println!(
            "{name:34}{:>9.0}{:>9.0}{:>9.0}{:>9.0}{:>12.0}",
            one(costs.logged),
            one(costs.flushed),
            one(costs.merged),
            one(costs.logged + costs.flushed + costs.merged),
            ROWS as f64 / begin.elapsed().as_secs_f64(),
        );
        if cars == 1_000 {
            read(&shelf, &mut dice)?;
            println!();
        }
    }
    Ok(())
}

/// Ten minutes of one car, and a single row.
fn read(shelf: &Sorted, dice: &mut Dice) -> Result<(), Box<dyn Error>> {
    const VISITS: usize = 2_000;
    println!("    {:.0} MB in {} runs", shelf.bytes() as f64 / 1e6, shelf.runs().len());
    let blocks = |before: u64| (shelf.costs().blocks.get() - before) as f64 / VISITS as f64;
    let (before, begin, mut rows) = (shelf.costs().blocks.get(), Instant::now(), 0);
    for _ in 0..VISITS {
        let (car, at) = (dice.below(1_000) as u32, 10 * dice.below(ROWS / 1_000 - 60));
        let end = key(car, at + 600);
        rows += shelf
            .from(&key(car, at))
            .take_while(|row| row.as_ref().is_ok_and(|(key, _)| **key < end[..]))
            .count();
    }
    let time = each(begin.elapsed(), VISITS);
    println!(
        "    ten minutes of one car: {} rows, {:.1} blocks, {time:.0} microseconds",
        rows / VISITS,
        blocks(before)
    );
    let (before, begin) = (shelf.costs().blocks.get(), Instant::now());
    for _ in 0..VISITS {
        let row = key(dice.below(1_000) as u32, 10 * dice.below(ROWS / 1_000));
        assert!(shelf.get(&row)?.is_some());
    }
    let time = each(begin.elapsed(), VISITS);
    println!("    a single row:           {:.2} blocks, {time:.0} microseconds", blocks(before));
    Ok(())
}
