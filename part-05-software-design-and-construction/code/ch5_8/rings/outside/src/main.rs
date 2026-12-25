//! Here, everything is plugged together. The program plays the same evening as `evening.py`:
//! `outside < ../evening.txt`

use std::{cell::Cell, io};

use office::Office;
use outside::{MemoryShelf, PaperBank, console};

fn main() -> io::Result<()> {
    let clock = Cell::new(0);
    let mut office = Office {
        shelf: MemoryShelf::default(),
        bank: PaperBank::default(),
        now: || clock.get(),
    };
    for line in io::stdin().lines() {
        let line = line?;
        let Some((time, wish)) = line.split_once(' ') else {
            continue;
        };
        clock.set(minutes(time).unwrap_or(clock.get()));
        println!("{line:30} {}", console::answer(&mut office, wish));
    }
    Ok(())
}

fn minutes(time: &str) -> Option<u32> {
    let (hours, minutes) = time.split_once(':')?;
    Some(60 * hours.parse::<u32>().ok()? + minutes.parse::<u32>().ok()?)
}
