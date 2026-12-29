//! Who hangs together with guest 4711? The same question as in `rings.py`, on a shelf by hand.
//!
//!     cargo run --release --example ring FILE
//!
//! `rings.py FILE` has written down who uses what.

use std::collections::HashMap;
use std::env;
use std::error::Error;
use std::fs;
use visits::{each, middle};
use ways::Ways;

fn main() -> Result<(), Box<dyn Error>> {
    let file = env::args().nth(1).ok_or("a file that rings.py has written, please")?;
    let text = fs::read_to_string(file)?;
    // Every guest and every thing gets the next free number, and this is its place.
    let mut places: HashMap<&str, u32> = HashMap::new();
    let mut links = Vec::new();
    for (guest, what) in text.lines().filter_map(|line| line.split_once('\t')) {
        let mut place = |name| {
            let next = places.len() as u32;
            *places.entry(name).or_insert(next)
        };
        links.push((place(guest), place(what)));
    }
    let begin = std::time::Instant::now();
    let ways = Ways::new(places.len(), &links);
    println!(
        "{} places and {} ways, laid out in {:.1} ms",
        places.len(),
        links.len(),
        begin.elapsed().as_secs_f64() * 1e3
    );

    let guest =
        |place: u32| places.iter().any(|(name, other)| *other == place && !name.contains(' '));
    let first = places["4711"];
    for (name, most) in [
        ("through everything", usize::MAX),
        ("not through a place with more than 50 neighbours", 50),
    ] {
        println!("\n{name}");
        for steps in 1..=7 {
            // From guest to guest, one step goes over two ways: to a thing, and to somebody else who uses it.
            let reach = ways.reach(first, 2 * steps, most);
            let people = reach.iter().filter(|(place, _)| guest(*place)).count();
            let time =
                middle(101, || drop(std::hint::black_box(ways.reach(first, 2 * steps, most))));
            println!("{steps:>10} steps{people:>8} people{:>8.0} microseconds", each(time, 1));
        }
    }
    Ok(())
}
