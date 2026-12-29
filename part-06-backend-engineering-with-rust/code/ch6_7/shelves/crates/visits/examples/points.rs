//! The ten best notes for a few words, and their points. `test_shelves.py` compares them with SQLite.
//!
//!     cargo run --release --example points FOLDER WORD ...

use std::error::Error;
use std::{env, fs};
use words::{Cards, words};

fn main() -> Result<(), Box<dyn Error>> {
    let mut told = env::args().skip(1);
    let folder = told.next().ok_or("a folder with notes.txt, please")?;
    let question: Vec<_> = told.map(|word| vec![word]).collect();
    let (mut cards, mut last) = (Cards::default(), 0);
    for (thing, note) in fs::read_to_string(format!("{folder}/notes.txt"))?
        .lines()
        .filter_map(|line| line.split_once('\t'))
    {
        last = thing.parse()?;
        cards.add(last, words(note));
    }
    for (thing, points) in cards.find(&question, 0..last + 1, 10) {
        println!("{thing}\t{points:.6}");
    }
    Ok(())
}
