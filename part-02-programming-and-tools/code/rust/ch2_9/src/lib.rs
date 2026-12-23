//! Chapter 2.9: the Rust ML ecosystem. Shared code for the programs in `src/bin/`.

use std::fs;
use std::io::{Error, ErrorKind};
use std::time::Instant;

pub const RIDES: &str = "../../python/data/rides.csv";
pub const FEATURES: &str = "../../python/data/fare_features.csv";

/// Runs `f` once and returns its time in milliseconds with its result.
pub fn timed_ms<T>(f: impl FnOnce() -> T) -> (f64, T) {
    let t = Instant::now();
    let out = f();
    (t.elapsed().as_secs_f64() * 1e3, out)
}

/// The ride columns this chapter uses, one `Vec` per column.
pub struct Rides {
    pub city: Vec<String>,
    pub distance: Vec<f64>,
    pub duration: Vec<f64>,
    pub fare: Vec<f64>,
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
pub fn load_rides(path: &str) -> Result<Rides, Error> {
    let text = fs::read_to_string(path)?;
    let mut r = Rides {
        city: Vec::new(),
        distance: Vec::new(),
        duration: Vec::new(),
        fare: Vec::new(),
    };
    for (i, line) in text.lines().enumerate().skip(1) {
        let mut f = line.split(',');
        r.city.push(
            f.nth(1)
                .ok_or_else(|| bad(format!("line {i}: no city")))?
                .to_string(),
        );
        f.next(); // start time
        r.distance.push(num(f.next(), i)?);
        r.duration.push(num(f.next(), i)?);
        r.fare.push(num(f.next(), i)?);
    }
    Ok(r)
}

/// The fare features of chapter 2.6, written by ch2_9_export.py: eight f32 features,
/// the fare, and whether the row is in the training set.
pub struct Features {
    pub x: Vec<[f32; 8]>,
    pub fare: Vec<f32>,
    pub train: Vec<bool>,
}

pub fn load_features(path: &str) -> Result<Features, Error> {
    let text = fs::read_to_string(path)?;
    let mut out = Features {
        x: Vec::new(),
        fare: Vec::new(),
        train: Vec::new(),
    };
    for (i, line) in text.lines().enumerate().skip(1) {
        let f: Vec<&str> = line.split(',').collect();
        if f.len() != 10 {
            return Err(bad(format!("line {i}: expected 10 fields")));
        }
        let mut row = [0.0f32; 8];
        for (v, s) in row.iter_mut().zip(&f[..8]) {
            *v = match *s {
                "true" => 1.0,
                "false" => 0.0,
                s => s.parse().map_err(|_| bad(format!("line {i}: '{s}'")))?,
            };
        }
        out.x.push(row);
        out.fare
            .push(f[8].parse().map_err(|_| bad(format!("line {i}: fare")))?);
        out.train.push(f[9] == "true");
    }
    Ok(out)
}

/// SplitMix64, the small reproducible generator of chapter 2.8, for shuffling.
pub struct SplitMix64(u64);

impl SplitMix64 {
    pub fn new(seed: u64) -> Self {
        SplitMix64(seed)
    }

    pub fn next_u64(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    /// Shuffles `v` in place (Fisher-Yates).
    pub fn shuffle<T>(&mut self, v: &mut [T]) {
        for i in (1..v.len()).rev() {
            v.swap(i, (self.next_u64() % (i as u64 + 1)) as usize);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn shuffle_is_a_reproducible_permutation() {
        let mut a: Vec<u32> = (0..1000).collect();
        let mut b = a.clone();
        SplitMix64::new(7).shuffle(&mut a);
        SplitMix64::new(7).shuffle(&mut b);
        assert_eq!(a, b, "the same seed gives the same order");
        assert_ne!(a, (0..1000).collect::<Vec<_>>(), "the order changed");
        a.sort_unstable();
        assert_eq!(
            a,
            (0..1000).collect::<Vec<_>>(),
            "no value lost or repeated"
        );
    }

    #[test]
    fn data_files_load_with_the_expected_shapes() {
        let r = load_rides(RIDES).expect("run the chapter 2.4 data script first");
        assert_eq!(r.fare.len(), 1_000_000);
        let f = load_features(FEATURES).expect("run ch2_9_export.py first");
        assert_eq!(f.x.len(), f.fare.len());
        assert_eq!(f.train.iter().filter(|t| !**t).count(), 10_000);
    }
}
