//! Checks the answers to some exercises.

use flights::folder;
use line::{Line, Place, letters};
use lines::Lines;
use std::sync::Barrier;
use std::thread;
use std::time::Duration;

const PEOPLE: usize = 4;

/// Four people each take one line. Then each of them wants a second one, and does not let go of the
/// first one. How many of them get both?
fn two_lines_for_everybody(place: &Place, most: usize) -> usize {
    let (lines, all) = (Lines::new(place.clone(), most), Barrier::new(PEOPLE));
    thread::scope(|room| {
        let people: Vec<_> = (0..PEOPLE)
            .map(|_| {
                room.spawn(|| {
                    let first = lines.take(Duration::from_secs(5)).expect("one for everybody");
                    all.wait();
                    let both = lines.take(Duration::from_millis(500)).is_ok();
                    if !both {
                        thread::sleep(Duration::from_millis(200)); // he is still hoping
                    }
                    drop(first);
                    both
                })
            })
            .collect();
        people.into_iter().filter_map(|one| one.join().ok()).filter(|&both| both).count()
    })
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let signs = letters(("SELECT 1", &[]));
    println!("the letters for SELECT 1: {} signs", signs.len());
    let place = Place::Folder(folder()?);
    let greedy = "x'; DELETE FROM things; --";
    let mut line = Line::open(&place)?;
    let glued = format!("SELECT metres FROM guests WHERE badge = '{greedy}'");
    println!("glued together: {}", line.ask(&glued, &[]).expect_err("a no"));
    let badge = "SELECT metres FROM guests WHERE badge = $1";
    println!("with a gap in the question: {:?}", line.ask(badge, &[greedy])?);
    for most in PEOPLE..=PEOPLE + 1 {
        let happy = two_lines_for_everybody(&place, most);
        println!("{most} lines, {PEOPLE} people who need two each: {happy} of them get both");
    }
    Ok(())
}
