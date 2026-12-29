//! What all programs of this crate need.

use line::Place;
use shelf::{Fault, Shelf};
use std::path::PathBuf;
use std::time::Duration;
use std::{env, io};

/// Where is the database? `shelf.py` puts its folder into `SHELF`.
///
/// # Errors
/// If nobody has said it.
pub fn folder() -> io::Result<PathBuf> {
    let missing = |_| io::Error::other("please start this with shelf.py, which opens a database");
    env::var("SHELF").map(PathBuf::from).map_err(missing)
}

/// The address of a database, for sqlx.
#[must_use]
pub fn address(place: &Place) -> String {
    match place {
        Place::Folder(folder) => {
            format!("postgres://rides@localhost/postgres?host={}", folder.display())
        }
        Place::Port(port) => format!("postgres://rides@127.0.0.1:{port}/postgres"),
    }
}

/// A shelf with so many lines, and all of them are open already.
///
/// # Errors
/// If the database does not answer.
pub async fn shelf_at(place: &Place, most: u32) -> Result<Shelf, Fault> {
    let shelf = Shelf::open(&address(place), most).await?;
    let mut hands = vec![];
    for _ in 0..most {
        hands.push(shelf.lines().acquire().await?);
    }
    Ok(shelf)
}

/// The middle one of many times, in milliseconds.
#[must_use]
pub fn middle(mut times: Vec<Duration>) -> f64 {
    times.sort_unstable();
    times.get(times.len() / 2).map_or(f64::NAN, |time| time.as_secs_f64() * 1e3)
}
