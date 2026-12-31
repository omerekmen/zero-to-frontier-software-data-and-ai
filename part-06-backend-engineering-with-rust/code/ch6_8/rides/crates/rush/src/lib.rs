//! What all programs of this crate need.

use old::Date;
use std::path::PathBuf;
use std::time::Duration;
use std::{env, fs, io};

/// Where is the database? `shelf.py` from chapter 6.6 puts its folder into `SHELF`.
///
/// # Errors
/// If nobody has said it.
pub fn shelf() -> io::Result<String> {
    let folder = said("SHELF")?;
    Ok(format!("postgres://rides@localhost/postgres?host={}", folder.display()))
}

/// Where is Redis? `board.py` puts its file into `BOARD`.
///
/// # Errors
/// If nobody has said it.
pub fn board() -> io::Result<PathBuf> {
    said("BOARD")
}

/// The last day of the year is over. What was found after this day is still on the shelf.
#[must_use]
pub fn since() -> Date {
    Date::from_ordinal_date(2026, 365 - 90).unwrap_or(Date::MIN)
}

fn said(name: &str) -> io::Result<PathBuf> {
    let missing = |_| io::Error::other("please start this with shelf.py and board.py");
    env::var(name).map(PathBuf::from).map_err(missing)
}

/// So long, this process has really worked until now, without any waiting.
///
/// # Errors
/// If there is no such process.
pub fn at_work(process: i32) -> io::Result<Duration> {
    let told = fs::read_to_string(format!("/proc/{process}/schedstat"))?;
    let first = told.split_whitespace().next().and_then(|n| n.parse().ok());
    first.map(Duration::from_nanos).ok_or_else(|| io::ErrorKind::InvalidData.into())
}

/// The middle one of many times, in milliseconds.
#[must_use]
pub fn middle(mut times: Vec<Duration>) -> f64 {
    times.sort_unstable();
    times.get(times.len() / 2).map_or(f64::NAN, |time| time.as_secs_f64() * 1e3)
}
