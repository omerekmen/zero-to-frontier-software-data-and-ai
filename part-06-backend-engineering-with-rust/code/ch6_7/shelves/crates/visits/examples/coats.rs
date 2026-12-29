//! A million coats in the cloakroom. What does it cost to hang one up, and to get it back?
//!
//!     cargo run --release --example coats

use keys::{FOR_EVER, Keys};
use std::error::Error;
use visits::{Dice, Folder, each, middle};

const COATS: u32 = 1_000_000;

fn main() -> Result<(), Box<dyn Error>> {
    let folder = Folder::new("coats")?;
    let path = folder.path().join("book");
    let mut keys = Keys::open(&path)?;
    let mut dice = Dice(67);
    let coat = [7; 100];
    let megabytes = |bytes: u64| bytes as f64 / 1e6;

    let time = middle(1, || {
        (0..COATS)
            .for_each(|n| keys.put(&n.to_be_bytes(), &coat, FOR_EVER).expect("there is room"));
    });
    println!("hang one up      {:>8.1} microseconds", each(time, COATS as usize));
    let time = middle(1, || {
        for _ in 0..COATS {
            let number = dice.below(u64::from(COATS)) as u32;
            assert!(keys.get(&number.to_be_bytes(), 0).is_ok_and(|coat| coat.is_some()));
        }
    });
    println!("get one          {:>8.1} microseconds", each(time, COATS as usize));
    println!("the book         {:>8.0} MB", megabytes(keys.bytes()));

    for _ in 0..4 * COATS {
        let number = dice.below(u64::from(COATS)) as u32;
        keys.put(&number.to_be_bytes(), &coat, FOR_EVER)?;
    }
    println!("four million changes later");
    println!("the book         {:>8.0} MB", megabytes(keys.bytes()));
    let time = middle(1, || keys = Keys::open(&path).expect("it was there a moment ago"));
    println!("open it again    {:>8.1} seconds", time.as_secs_f64());
    let time = middle(1, || keys.tidy_up(0).expect("there is room"));
    println!("tidy up          {:>8.1} seconds", time.as_secs_f64());
    println!("the book         {:>8.0} MB, and {} coats", megabytes(keys.bytes()), keys.len());
    Ok(())
}
