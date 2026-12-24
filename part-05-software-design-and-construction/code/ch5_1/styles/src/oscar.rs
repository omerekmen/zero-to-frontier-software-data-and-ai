//! Oscar: every kind of ride knows its own price, and the statement guards its numbers.

pub trait Ride {
    /// In cents.
    fn price(&self) -> u64;

    fn cancelled(&self) -> bool {
        false // whoever knows better writes his own answer
    }
}

pub struct City {
    pub km: u32,
}

pub struct Airport {
    pub km: u32,
}

/// Any ride at all, and it did not take place.
pub struct Cancelled<R>(pub R);

impl Ride for City {
    fn price(&self) -> u64 {
        325 + 95 * u64::from(self.km)
    }
}

impl Ride for Airport {
    fn price(&self) -> u64 {
        2000
    }
}

impl<R: Ride> Ride for Cancelled<R> {
    fn price(&self) -> u64 {
        self.0.price()
    }

    fn cancelled(&self) -> bool {
        true
    }
}

/// The two numbers are private: outside of this file, nobody can change them.
#[derive(Default)]
pub struct Statement {
    total: u64,
    number: u32,
}

impl Statement {
    pub fn add(&mut self, ride: &dyn Ride) {
        if !ride.cancelled() {
            self.total += ride.price();
            self.number += 1;
        }
    }

    pub fn payout(&self) -> u64 {
        let bonus = if self.number >= 5 { 1000 } else { 0 };
        self.total * 80 / 100 + bonus
    }
}

pub fn payout(rides: &[Box<dyn Ride>]) -> u64 {
    let mut statement = Statement::default();
    for ride in rides {
        statement.add(ride.as_ref());
    }
    statement.payout()
}
