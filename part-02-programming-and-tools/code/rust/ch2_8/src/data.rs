//! Loading the ride table of chapter 2.4 into an ndarray matrix.

use ndarray::Array2;
use std::fs;
use std::io::{Error, ErrorKind};

pub const RIDES: &str = "../../python/data/rides.csv";
pub const CITIES_CSV: &str = "../../python/data/cities.csv";

/// The numeric columns, in the order they are stored in `Rides::x`.
pub const COLUMNS: [&str; 3] = ["distance_km", "duration_min", "fare_eur"];

pub struct Rides {
    /// One row per ride: distance_km, duration_min, fare_eur.
    pub x: Array2<f64>,
    /// For each ride, an index into `cities`.
    pub city: Vec<usize>,
    pub cities: Vec<String>,
}

fn bad(msg: String) -> Error {
    Error::new(ErrorKind::InvalidData, msg)
}

fn num(field: Option<&str>, line: usize) -> Result<f64, Error> {
    let text = field.ok_or_else(|| bad(format!("line {line}: missing field")))?;
    text.parse()
        .map_err(|_| bad(format!("line {line}: '{text}' is not a number")))
}

/// Reads rides.csv: ride_id, city, start, distance_km, duration_min, fare_eur, payment, rating.
pub fn load(path: &str) -> Result<Rides, Error> {
    let text = fs::read_to_string(path)?;
    let mut values = Vec::with_capacity(3_000_000);
    let mut city = Vec::with_capacity(1_000_000);
    let mut cities: Vec<String> = Vec::new();
    for (i, line) in text.lines().enumerate().skip(1) {
        let mut f = line.split(',');
        let name = f.nth(1).ok_or_else(|| bad(format!("line {i}: no city")))?;
        let c = match cities.iter().position(|c| c == name) {
            Some(c) => c,
            None => {
                cities.push(name.to_string());
                cities.len() - 1
            }
        };
        f.next(); // start time
        values.push(num(f.next(), i)?);
        values.push(num(f.next(), i)?);
        values.push(num(f.next(), i)?);
        city.push(c);
    }
    let n = city.len();
    let x = Array2::from_shape_vec((n, 3), values).map_err(|e| bad(e.to_string()))?;
    Ok(Rides { x, city, cities })
}

/// The true tariffs the data was generated from: (city, base fare, price per km).
pub fn tariffs(path: &str) -> Result<Vec<(String, f64, f64)>, Error> {
    let text = fs::read_to_string(path)?;
    let mut out = Vec::new();
    for (i, line) in text.lines().enumerate().skip(1) {
        let f: Vec<&str> = line.split(',').collect();
        if f.len() != 4 {
            return Err(bad(format!("line {i}: expected 4 fields")));
        }
        out.push((f[0].to_string(), num(Some(f[2]), i)?, num(Some(f[3]), i)?));
    }
    Ok(out)
}
