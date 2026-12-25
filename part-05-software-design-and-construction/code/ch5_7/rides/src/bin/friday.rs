//! The same Friday as in `replay.py`, and the same three numbers.

use rides::{
    booking::{Request, RequestId},
    driving::DriverId,
    money::Money,
    office::{News, Office},
};

/// After midnight, it is still Friday for us.
fn at(clock: &str) -> u32 {
    let (hours, minutes) = clock.split_once(':').expect("a time");
    let hours: u32 = hours.parse().expect("hours");
    let minutes: u32 = minutes.parse().expect("minutes");
    60 * (hours + if hours < 6 { 24 } else { 0 }) + minutes
}

fn main() {
    let text = include_str!("../../../friday.csv");
    let mut office = Office::default();
    for line in text.lines().skip(1) {
        let row: Vec<&str> = line.split(',').collect();
        let [
            number,
            _,
            driver,
            asked,
            accepted,
            got_in,
            _,
            cancelled,
            cents,
            payers,
        ] = row[..]
        else {
            panic!("a line with other columns: {line}");
        };
        let id = RequestId(number.parse().expect("a number"));
        let price = Money::euros(cents.parse().unwrap_or(0));
        let mut request = Request::new(id, at(asked), price, false);
        let mut news = Vec::new();
        if !accepted.is_empty() {
            let driver = DriverId(driver.parse().expect("a driver"));
            let accepted = request.accept(driver, at(accepted) + 9).expect("open");
            news.push(News::Accepted(accepted));
        }
        if !cancelled.is_empty() {
            let cancelled = request.cancel(at(cancelled)).expect("not cancelled yet");
            news.push(News::Cancelled(cancelled));
        }
        office.requests.insert(id.0, request);
        for news in &news {
            office.tell(news).expect("every driver was free");
        }
        if !got_in.is_empty() {
            let driver = DriverId(driver.parse().expect("a driver"));
            let trip = office.trip_of(driver, false);
            trip.get_in(id).expect("expected");
            let news = News::GotOut(trip.get_out(id).expect("on board"));
            office.tell(&news).expect("a bill");
            let bill = office.bills.get_mut(&id.0).expect("a bill");
            let people = payers.parse().expect("payers");
            bill.split(people).expect("nobody has paid yet");
        }
    }
    let trips = || office.trips.values().flatten();
    let real = trips().filter(|trip| !trip.arrived().is_empty()).count();
    let parts: usize = office.bills.values().map(rides::billing::Bill::parts).sum();
    println!("{} requests", office.requests.len());
    println!(
        "{real} trips, and {} times a driver set off for nothing",
        trips().count() - real
    );
    println!("{} bills with {parts} parts", office.bills.len());
}
