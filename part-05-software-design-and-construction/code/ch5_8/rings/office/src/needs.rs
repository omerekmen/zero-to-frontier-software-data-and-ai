//! What the office needs from the world. It says what, and not how.

use std::collections::BTreeMap;

use model::{billing::Bill, booking::Request, driving::Trip, money::Money};

use crate::No;

/// What stands on the shelf: requests, guests and bills by number, and trips by driver.
#[derive(Clone, Default)]
pub struct Boxes {
    pub requests: BTreeMap<u32, Request>,
    pub guests: BTreeMap<u32, String>,
    pub trips: BTreeMap<u32, Vec<Trip>>,
    pub bills: BTreeMap<u32, Bill>,
}

pub trait Shelf {
    /// If the job ends well, everything is kept. If not, everything is forgotten.
    ///
    /// # Errors
    /// Whatever goes wrong in the job.
    fn work<T>(&mut self, job: impl FnOnce(&mut Boxes) -> Result<T, No>) -> Result<T, No>;
}

/// The bank says no.
#[derive(Debug)]
pub struct Refused;

pub trait Bank {
    /// It takes the money for a bill only once.
    ///
    /// # Errors
    /// If the guest has no money.
    fn charge(&mut self, bill: u32, guest: &str, amount: Money) -> Result<(), Refused>;
}
