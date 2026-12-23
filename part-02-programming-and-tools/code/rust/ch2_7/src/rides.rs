//! Parsing the ride table of chapter 2.4 from CSV, with errors as values.

use std::collections::HashMap;
use std::fmt;
use std::fs;
use std::str::FromStr;

/// How a ride was paid.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Payment {
    Card,
    Cash,
}

/// One row of rides.csv.
#[derive(Debug, Clone, PartialEq)]
pub struct Ride {
    pub id: u64,
    pub city: String,
    pub distance_km: f64,
    pub fare_eur: f64,
    pub payment: Payment,
    pub rating: Option<u8>, // missing for about 15% of rides
}

/// Everything that can go wrong with one line.
#[derive(Debug, PartialEq)]
pub enum ParseError {
    WrongFieldCount(usize),
    BadNumber { field: &'static str, text: String },
    UnknownPayment(String),
}

impl fmt::Display for ParseError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ParseError::WrongFieldCount(n) => write!(f, "expected 8 fields, found {n}"),
            ParseError::BadNumber { field, text } => write!(f, "{field}: '{text}' is not a number"),
            ParseError::UnknownPayment(p) => write!(f, "unknown payment '{p}'"),
        }
    }
}

impl std::error::Error for ParseError {}

fn number<T: FromStr>(field: &'static str, text: &str) -> Result<T, ParseError> {
    text.parse().map_err(|_| ParseError::BadNumber {
        field,
        text: text.to_string(),
    })
}

impl FromStr for Ride {
    type Err = ParseError;

    fn from_str(line: &str) -> Result<Self, Self::Err> {
        let f: Vec<&str> = line.split(',').collect();
        if f.len() != 8 {
            return Err(ParseError::WrongFieldCount(f.len()));
        }
        let payment = match f[6] {
            "card" => Payment::Card,
            "cash" => Payment::Cash,
            other => return Err(ParseError::UnknownPayment(other.to_string())),
        };
        let rating = if f[7].is_empty() {
            None
        } else {
            Some(number("rating", f[7])?)
        };
        Ok(Ride {
            id: number("ride_id", f[0])?,
            city: f[1].to_string(),
            distance_km: number("distance_km", f[3])?,
            fare_eur: number("fare_eur", f[5])?,
            payment,
            rating,
        })
    }
}

/// Reads a whole file; returns the rides and the number of lines that failed to parse.
pub fn load(path: &str) -> Result<(Vec<Ride>, usize), std::io::Error> {
    let text = fs::read_to_string(path)?;
    let mut rides = Vec::new();
    let mut bad = 0;
    for line in text.lines().skip(1) {
        match line.parse::<Ride>() {
            Ok(r) => rides.push(r),
            Err(_) => bad += 1,
        }
    }
    Ok((rides, bad))
}

/// Mean fare per city, sorted by city name.
pub fn mean_fare_by_city(rides: &[Ride]) -> Vec<(String, f64, usize)> {
    let mut sums: HashMap<&str, (f64, usize)> = HashMap::new();
    for r in rides {
        let e = sums.entry(r.city.as_str()).or_insert((0.0, 0));
        e.0 += r.fare_eur;
        e.1 += 1;
    }
    let mut out: Vec<_> = sums
        .into_iter()
        .map(|(c, (s, n))| (c.to_string(), s / n as f64, n))
        .collect();
    out.sort_by(|a, b| a.0.cmp(&b.0));
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_a_good_line() {
        let r: Ride = "0,Madrid,2026-02-20 08:28:52,1.17,8.2,4.14,card,4"
            .parse()
            .unwrap();
        assert_eq!(r.city, "Madrid");
        assert_eq!(r.rating, Some(4));
        assert_eq!(r.payment, Payment::Card);
    }

    #[test]
    fn missing_rating_is_none() {
        let r: Ride = "1,Porto,2026-01-02 10:00:00,2.0,9.0,5.0,cash,"
            .parse()
            .unwrap();
        assert_eq!(r.rating, None);
    }

    #[test]
    fn reports_what_went_wrong() {
        let e = "2,Porto,x,abc,9.0,5.0,cash,3".parse::<Ride>().unwrap_err();
        assert_eq!(e.to_string(), "distance_km: 'abc' is not a number");
        let e = "3,Porto,x,1.0,9.0,5.0,bitcoin,3"
            .parse::<Ride>()
            .unwrap_err();
        assert_eq!(e, ParseError::UnknownPayment("bitcoin".into()));
        assert_eq!(
            "a,b".parse::<Ride>().unwrap_err(),
            ParseError::WrongFieldCount(2)
        );
    }
}
