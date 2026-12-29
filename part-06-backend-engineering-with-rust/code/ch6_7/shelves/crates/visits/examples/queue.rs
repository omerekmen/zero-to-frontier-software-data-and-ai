//! A queue on a sorted shelf. New work comes at the end, and what is done is taken away at the front.
//! There are never more than ten pieces of work. How long does it take to find the first one?
//!
//!     cargo run --release --example queue

use sorted::{Plan, Sorted};
use std::error::Error;
use visits::{Folder, each, middle};

fn main() -> Result<(), Box<dyn Error>> {
    let folder = Folder::new("queue")?;
    let mut shelf = Sorted::new(folder.path().to_owned(), Plan::default())?;
    println!("{:>12}{:>12}{:>16}{:>18}", "done", "waiting", "gravestones", "microseconds");
    let mut done = 0u64;
    for goal in [0, 100, 1_000, 10_000, 100_000] {
        while done < goal {
            shelf.put(&(done + 10).to_be_bytes(), b"bring it home")?;
            shelf.remove(&done.to_be_bytes())?;
            done += 1;
        }
        if goal == 0 {
            for work in 0..10u64 {
                shelf.put(&work.to_be_bytes(), b"bring it home")?;
            }
        }
        first(&shelf, done);
    }
    shelf.tidy_up()?;
    println!("after tidying up");
    first(&shelf, done);
    Ok(())
}

/// Asks for the first piece of work.
fn first(shelf: &Sorted, done: u64) {
    let before = shelf.costs().graves.get();
    let work = shelf.from(&[]).next().and_then(Result::ok).map(|(key, _)| key);
    assert_eq!(work, Some(done.to_be_bytes().to_vec()));
    let graves = shelf.costs().graves.get() - before;
    let time = middle(101, || drop(std::hint::black_box(shelf.from(&[]).next())));
    println!("{done:>12}{:>12}{graves:>16}{:>18.0}", shelf.from(&[]).count(), each(time, 1));
}
