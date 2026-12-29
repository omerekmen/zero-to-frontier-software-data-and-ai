//! What all the programs need that go to the shelves: dice, a clock, and a folder of their own.

use std::path::{Path, PathBuf};
use std::time::{Duration, Instant};
use std::{env, fs, io, process};

/// Dice that always fall in the same way.
#[derive(Debug, Clone)]
pub struct Dice(pub u64);

impl Dice {
    /// A number below this one.
    pub fn below(&mut self, limit: u64) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut number = self.0;
        number = (number ^ number >> 30).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        number = (number ^ number >> 27).wrapping_mul(0x94D0_49BB_1331_11EB);
        ((u128::from(number ^ number >> 31) * u128::from(limit)) >> 64) as u64
    }
}

/// How long does it take? The middle one of a few rounds.
pub fn middle(rounds: usize, mut round: impl FnMut()) -> Duration {
    let mut all: Vec<_> = (0..rounds)
        .map(|_| {
            let begin = Instant::now();
            round();
            begin.elapsed()
        })
        .collect();
    all.sort_unstable();
    all[rounds / 2]
}

/// The microseconds of one step, if so many of them have taken so long.
#[must_use]
pub fn each(all: Duration, steps: usize) -> f64 {
    all.as_secs_f64() * 1e6 / steps as f64
}

/// An empty folder, which is gone at the end.
#[derive(Debug)]
pub struct Folder(PathBuf);

impl Folder {
    /// Makes one.
    pub fn new(name: &str) -> io::Result<Self> {
        let path = env::temp_dir().join(format!("{name}-{}", process::id()));
        fs::create_dir(&path)?;
        Ok(Self(path))
    }

    /// Where is it?
    #[must_use]
    pub fn path(&self) -> &Path {
        &self.0
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}
