//! From a line of the file to a ride, or to a problem that says what is wrong.

use std::fmt;

use crate::invoice::{End, Ride};
use crate::units::{Km, Seconds};

#[derive(Debug, PartialEq)]
pub enum Problem {
    Missing(&'static str),
    NotANumber { what: &'static str, text: String },
    UnknownWord(String),
}

impl fmt::Display for Problem {
    fn fmt(&self, out: &mut fmt::Formatter) -> fmt::Result {
        match self {
            Problem::Missing(what) => write!(out, "the {what} is missing"),
            Problem::NotANumber { what, text } => {
                write!(out, "the {what} must be a whole number, and not {text:?}")
            }
            Problem::UnknownWord(word) => write!(out, "nobody knows the word {word:?}"),
        }
    }
}

impl std::error::Error for Problem {}

fn number(what: &'static str, text: &str) -> Result<u64, Problem> {
    text.parse().map_err(|_| Problem::NotANumber { what, text: text.to_string() })
}

pub fn read_ride(line: &str) -> Result<Ride, Problem> {
    let mut fields = line.split(',');
    let mut next = |what| fields.next().ok_or(Problem::Missing(what));

    let ordered_at = next("time")?;
    let kind = next("kind")?;
    let distance = next("distance")?;
    let end = next("end")?;
    let seconds = next("number of seconds")?;

    let hour = number("hour", ordered_at.get(11..13).unwrap_or_default())?;
    if hour > 23 {
        return Err(Problem::UnknownWord(ordered_at.to_string()));
    }
    // Since November, the new app of the drivers has been writing 7 kilometres as 7.0.
    let distance = distance.strip_suffix(".0").unwrap_or(distance);
    Ok(Ride {
        ordered_at: ordered_at.to_string(),
        hour: hour as u8,
        to_airport: match kind {
            "airport" => true,
            "city" => false,
            _ => return Err(Problem::UnknownWord(kind.to_string())),
        },
        distance: Km(number("kilometres", distance)?),
        end: match end {
            "done" => End::Done,
            "cancelled" => End::CancelledAfter(Seconds(number("seconds", seconds)?)),
            _ => return Err(Problem::UnknownWord(end.to_string())),
        },
    })
}

/// All rides of a file, or all of its problems with their lines.
pub fn read_rides(text: &str) -> Result<Vec<Ride>, Vec<(usize, Problem)>> {
    let mut rides = Vec::new();
    let mut problems = Vec::new();
    for (number, line) in (1..).zip(text.lines()).skip(1) {
        match read_ride(line) {
            Ok(ride) => rides.push(ride),
            Err(problem) => problems.push((number, problem)),
        }
    }
    if problems.is_empty() { Ok(rides) } else { Err(problems) }
}
