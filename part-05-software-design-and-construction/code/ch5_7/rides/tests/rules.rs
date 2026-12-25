//! The same rules as in `test_rides.py`, seen from outside.

use rides::{
    NotPossible,
    billing::{Bill, Reason},
    booking::{Request, RequestId, offer},
    driving::{DriverId, Trip},
    money::{Currency, Money},
    office::{News, Office},
};

const BEN: DriverId = DriverId(8);

/// These guests want a car at minute 0, and Ben promises to be there after nine minutes.
fn office(guests: &[u32], shared: bool) -> Office {
    let mut office = Office::default();
    for &guest in guests {
        let mut request = Request::new(RequestId(guest), 0, offer(42, shared), shared);
        let news = News::Accepted(request.accept(BEN, 9).unwrap());
        office.requests.insert(guest, request);
        office.tell(&news).unwrap();
    }
    office
}

fn cancel(office: &mut Office, guest: u32, now: u32) {
    let request = office.requests.get_mut(&guest).unwrap();
    let news = News::Cancelled(request.cancel(now).unwrap());
    office.tell(&news).unwrap();
}

#[test]
fn whoever_cancels_late_pays_unless_the_driver_is_very_late() {
    for (minute, bills) in [(5, 0), (6, 1), (19, 1), (20, 0)] {
        let mut office = office(&[1], false);
        cancel(&mut office, 1, minute);
        assert_eq!(office.bills.len(), bills, "minute {minute}");
    }
}

#[test]
fn a_full_car_takes_nobody() {
    let mut trip = Trip::new(BEN, true, 4);
    for guest in 1..=4 {
        trip.take(RequestId(guest), true).unwrap();
    }
    assert_eq!(
        trip.take(RequestId(5), true),
        Err(NotPossible("the car is full"))
    );
}

#[test]
fn nobody_has_to_sit_next_to_a_stranger() {
    let mut trip = Trip::new(BEN, true, 4);
    trip.take(RequestId(1), true).unwrap();
    assert!(trip.take(RequestId(2), false).is_err());
}

#[test]
fn if_one_guest_cancels_the_trip_of_the_other_goes_on() {
    let mut office = office(&[1, 2], true);
    let trip = office.trip_of(BEN, true);
    trip.get_in(RequestId(1)).unwrap();
    cancel(&mut office, 2, 9);
    let news = office.trip_of(BEN, true).get_out(RequestId(1)).unwrap();
    office.tell(&News::GotOut(news)).unwrap();
    assert_eq!(office.bills[&2].reason(), Reason::LateNo);
    assert_eq!(office.bills[&1].amount(), Money::euros(507));
}

#[test]
fn whoever_sits_in_the_car_pays_for_the_trip_and_only_once() {
    let mut office = office(&[1], false);
    office.trip_of(BEN, false).get_in(RequestId(1)).unwrap();
    cancel(&mut office, 1, 9);
    assert!(office.bills.is_empty());
    let news = office.trip_of(BEN, false).get_out(RequestId(1)).unwrap();
    office.tell(&News::GotOut(news)).unwrap();
    let bill = office.bills.get_mut(&1).unwrap();
    assert_eq!(bill.pay(0), Ok(Money::euros(724)));
    assert!(bill.pay(0).is_err());
}

#[test]
fn the_parts_of_a_bill_always_add_up() {
    for people in 1..8 {
        let mut bill = Bill::new(Reason::Trip, Money::euros(1000));
        bill.split(people).unwrap();
        let paid: u64 = (0..bill.parts())
            .map(|part| bill.pay(part).unwrap().cents())
            .sum();
        assert_eq!(paid, 1000);
    }
}

#[test]
fn euros_and_francs_cannot_be_added() {
    let francs = Money::new(1000, Currency::Chf);
    assert_eq!(Money::euros(1000).plus(francs), None);
    assert_eq!(Money::euros(1000), Money::euros(1000));
}
