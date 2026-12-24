//! What the chapter promises about the Rust version.

use crate::invoice::{End, Ride, invoice, price, total};
use crate::old::calc;
use crate::reading::{Problem, read_ride, read_rides};
use crate::units::{Cents, Km, Seconds};

const NOVEMBER: &str = include_str!("../../november.csv");

fn ride(hour: u8, end: End) -> Ride {
    Ride { ordered_at: String::new(), hour, to_airport: false, distance: Km(5), end }
}

#[test]
fn a_ride_by_day_by_night_and_cancelled() {
    assert_eq!(price(&ride(18, End::Done)), Cents(800));
    assert_eq!(price(&ride(22, End::Done)), Cents(1000));
    assert_eq!(price(&ride(23, End::CancelledAfter(Seconds(300)))), Cents(0));
    assert_eq!(price(&ride(23, End::CancelledAfter(Seconds(301)))), Cents(300));
}

#[test]
fn the_museum_pays_the_same_as_in_python() {
    let rides = read_rides(NOVEMBER).unwrap();
    assert_eq!((rides.len(), total(&rides)), (412, Cents(411_750)));
}

#[test]
fn both_programs_agree_on_a_good_file() {
    let good = NOVEMBER.replace(".0,", ",");
    assert_eq!(calc(&good), invoice(&read_rides(&good).unwrap()));
}

#[test]
fn a_problem_says_what_is_wrong() {
    let seven = read_ride("2026-11-07 12:00,city,seven,done,");
    let expected = Problem::NotANumber { what: "kilometres", text: "seven".into() };
    assert_eq!(seven, Err(expected));
    assert_eq!(read_ride("the end"), Err(Problem::Missing("kind")));
    assert_eq!(
        read_ride("2026-11-07 12:00,boat,7,done,").unwrap_err().to_string(),
        "nobody knows the word \"boat\""
    );
}
