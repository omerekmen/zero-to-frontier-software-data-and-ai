//! Two shelves that fit into the same place.

use std::convert::Infallible;
use std::fs::{self, OpenOptions};
use std::io::{self, Write};
use std::path::PathBuf;

use crate::needs::{Ride, Shelf};

/// Keeps rides in memory. Nothing can go wrong here, and the type says so.
#[derive(Default)]
pub struct MemoryShelf {
    kept: Vec<Ride>,
}

impl Shelf for MemoryShelf {
    type Problem = Infallible;

    fn add(&mut self, ride: Ride) -> Result<(), Infallible> {
        self.kept.push(ride);
        Ok(())
    }

    fn rides(&self) -> Result<Vec<Ride>, Infallible> {
        Ok(self.kept.clone())
    }
}

/// Keeps rides in a text file, one line for each.
pub struct TextShelf {
    pub path: PathBuf,
}

fn read(line: &str) -> Option<Ride> {
    let mut fields = line.split(',');
    Some(Ride {
        number: fields.next()?.parse().ok()?,
        guest: fields.next()?.to_string(),
        driver: fields.next()?.to_string(),
        price: fields.next()?.parse().ok()?,
    })
}

impl Shelf for TextShelf {
    type Problem = io::Error;

    fn add(&mut self, ride: Ride) -> io::Result<()> {
        let mut file = OpenOptions::new().create(true).append(true).open(&self.path)?;
        writeln!(file, "{},{},{},{}", ride.number, ride.guest, ride.driver, ride.price)
    }

    fn rides(&self) -> io::Result<Vec<Ride>> {
        if !self.path.exists() {
            return Ok(Vec::new());
        }
        let text = fs::read_to_string(&self.path)?;
        let broken = || io::Error::other("a line that is not a ride");
        text.lines().map(|line| read(line).ok_or_else(broken)).collect()
    }
}

/// Sorts its rides by number. This looks tidy, and breaks a promise.
#[derive(Default)]
pub struct TidyShelf {
    kept: Vec<Ride>,
}

impl Shelf for TidyShelf {
    type Problem = Infallible;

    fn add(&mut self, ride: Ride) -> Result<(), Infallible> {
        self.kept.push(ride);
        self.kept.sort_by_key(|ride| ride.number);
        Ok(())
    }

    fn rides(&self) -> Result<Vec<Ride>, Infallible> {
        Ok(self.kept.clone())
    }
}
