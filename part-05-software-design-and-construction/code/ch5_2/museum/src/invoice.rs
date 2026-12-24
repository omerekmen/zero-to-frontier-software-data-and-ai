//! What a ride costs, and what the museum has to pay.

use std::fmt::Write;

use crate::units::{Cents, Km, Seconds};

const BASE_PRICE: Cents = Cents(325);
const PRICE_PER_KM: Cents = Cents(95);
const AIRPORT_PRICE: Cents = Cents(2000);
const CANCELLATION_FEE: Cents = Cents(300);

const FREE_TIME: Seconds = Seconds(5 * 60); // so long, cancelling costs nothing
const NIGHT_BEGINS: u8 = 22;
const NIGHT_ENDS: u8 = 6;
const NIGHT_PERCENT: u64 = 125;
const RIDES_FOR_DISCOUNT: usize = 20;
const DISCOUNTED_PERCENT: u64 = 90;

#[derive(Clone, Debug, PartialEq)]
pub enum End {
    Done,
    CancelledAfter(Seconds),
}

#[derive(Clone, Debug, PartialEq)]
pub struct Ride {
    pub ordered_at: String,
    pub hour: u8,
    pub to_airport: bool,
    pub distance: Km,
    pub end: End,
}

fn is_night(hour: u8) -> bool {
    !(NIGHT_ENDS..NIGHT_BEGINS).contains(&hour)
}

fn fee(waited: Seconds) -> Cents {
    if waited > FREE_TIME { CANCELLATION_FEE } else { Cents(0) }
}

pub fn price(ride: &Ride) -> Cents {
    if let End::CancelledAfter(waited) = ride.end {
        return fee(waited);
    }
    let by_day = if ride.to_airport {
        AIRPORT_PRICE
    } else {
        Cents(BASE_PRICE.0 + PRICE_PER_KM.0 * ride.distance.0)
    };
    if is_night(ride.hour) { by_day.percent(NIGHT_PERCENT) } else { by_day }
}

pub fn total(rides: &[Ride]) -> Cents {
    let sum: Cents = rides.iter().map(price).sum();
    let driven = rides.iter().filter(|ride| ride.end == End::Done).count();
    if driven >= RIDES_FOR_DISCOUNT { sum.percent(DISCOUNTED_PERCENT) } else { sum }
}

pub fn invoice(rides: &[Ride]) -> String {
    let mut text = String::new();
    for ride in rides {
        let amount = price(ride);
        if amount > Cents(0) {
            let _ = writeln!(text, "{} {amount:>8}", ride.ordered_at);
        }
    }
    let _ = writeln!(text, "to pay {:>18}", total(rides));
    text
}
