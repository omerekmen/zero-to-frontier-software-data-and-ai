//! Whoever changes something himself does not need a bell for it. `shelf.py` from chapter 6.6 opens
//! the year for this test.

use shelf::{Date, Lying, Shelf, Wanted};
use std::env;
use words::{Cents, Guest, Ride, Thing};

const HOTEL: Guest = Guest(9);

fn day(day: u16) -> Date {
    Date::from_ordinal_date(2026, day).expect("a day")
}

async fn page(shelf: &Shelf) -> Vec<Lying> {
    let all = Wanted::default();
    shelf.mine(HOTEL, Thing(0), day(275), &all, 1_000).await.expect("a page")
}

#[tokio::test]
#[ignore = "needs a database"]
async fn whoever_has_written_it_sees_it_at_once() {
    let folder = env::var("SHELF").expect("please start this with shelf.py");
    let address = format!("postgres://rides@localhost/postgres?host={folder}");
    let shelf = Shelf::open(&address, 2).await.expect("a database");
    shelf.renew().await.expect("the bells");
    shelf.wake_up(); // this is a lie. Nobody listens here, so only the house itself can know it

    let before = page(&shelf).await;
    let ride = "SELECT max(ride) FROM rides WHERE guest = 9";
    let ride: i32 = sqlx::query_scalar(ride).fetch_one(shelf.lines()).await.expect("a ride");
    let found = shelf.find(Ride(ride.cast_unsigned()), "grey hat", day(365)).await;
    let hat = found.expect("the shelf").expect("a number");
    let now = page(&shelf).await;
    assert_eq!(now.len(), before.len() + 1);
    assert_eq!(
        now.last().map(|lying| (lying.thing.cast_unsigned(), lying.promised)),
        Some((hat.0, None))
    );

    let days = (day(365), day(275));
    let asked = shelf.bring(HOTEL, hat, ("Reception", None), Cents(830), days).await;
    assert!(asked.expect("the shelf").is_some());
    assert_eq!(page(&shelf).await.last().map(|lying| lying.promised), Some(Some(830)));

    shelf.forget(hat).await.expect("the shelf");
    assert_eq!(page(&shelf).await.last().map(|lying| lying.promised), Some(None));
}
