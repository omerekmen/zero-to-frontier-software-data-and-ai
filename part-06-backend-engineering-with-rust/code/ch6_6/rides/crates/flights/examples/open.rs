//! Is it worth it to keep the lines open? Eight people ask 4,000 small questions in all.

use flights::folder;
use line::{Line, Place};
use lines::Lines;
use std::sync::atomic::{AtomicU32, AtomicU64, Ordering::Relaxed};
use std::thread;
use std::time::{Duration, Instant};

const PEOPLE: usize = 8;
const QUESTIONS: u32 = 4_000;
const DOOR: &str = "SELECT metres FROM guests WHERE badge = $1";

/// Everybody goes on until all questions are asked.
fn all(name: &str, ask: impl Fn() + Sync) {
    let (asked, waited, begin) = (AtomicU32::new(0), AtomicU64::new(0), Instant::now());
    thread::scope(|room| {
        for _ in 0..PEOPLE {
            room.spawn(|| {
                while asked.fetch_add(1, Relaxed) < QUESTIONS {
                    let begin = Instant::now();
                    ask();
                    let took = begin.elapsed().as_micros();
                    waited.fetch_add(u64::try_from(took).unwrap_or(u64::MAX), Relaxed);
                }
            });
        }
    });
    let speed = f64::from(QUESTIONS) / begin.elapsed().as_secs_f64();
    let each = Duration::from_micros(waited.into_inner() / u64::from(QUESTIONS));
    println!("{name:34}{speed:8.0} answers a second, {each:?} each");
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let place = Place::Folder(folder()?);
    all("a new line for every question", || {
        let mut line = Line::open(&place).expect("the database is open");
        assert_eq!(line.ask(DOOR, &["ana-17"]).expect("an answer").len(), 1);
    });
    let lines = Lines::new(place.clone(), PEOPLE);
    all("lines out of our box", || {
        let mut line = lines.take(Duration::from_secs(5)).expect("a line for everybody");
        assert_eq!(line.ask(DOOR, &["ana-17"]).expect("an answer").len(), 1);
    });
    let (open, free) = lines.open_and_free();
    println!("{:34}{open:8} lines are open, {free} of them are free", "the box afterwards");
    Ok(())
}
