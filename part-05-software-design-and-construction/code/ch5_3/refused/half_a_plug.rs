//! A shelf that can take rides, but does not give them back.

pub trait Shelf {
    fn add(&mut self, ride: u32);
    fn rides(&self) -> Vec<u32>;
}

pub struct BlackHole;

impl Shelf for BlackHole {
    fn add(&mut self, _ride: u32) {}
}

fn main() {}
