//! What the office needs from the world.

use std::error::Error;

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Ride {
    pub number: u32,
    pub guest: String,
    pub driver: String,
    pub price: u64, // in cents
}

/// A place that keeps rides.
///
/// A new shelf is empty. Rides come out in the order in which they went in,
/// and the same ride may come twice.
pub trait Shelf {
    /// What can go wrong is different for every shelf.
    type Problem: Error;

    fn add(&mut self, ride: Ride) -> Result<(), Self::Problem>;
    fn rides(&self) -> Result<Vec<Ride>, Self::Problem>;
}

/// A way to tell somebody something. The whole text arrives.
pub trait Post {
    fn send(&mut self, to: &str, text: &str);
}
