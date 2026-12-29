//! Whoever asks every question once finds nearly everything that the compiler does not see. This needs
//! a real database: `uv run --frozen shelf.py cargo test -- --include-ignored`

use shelf::{Date, Shelf, TABLES, Wanted};
use std::env;
use std::error::Error;
use words::{Cents, Guest, Ride, Thing};

const HOTEL: Guest = Guest(9);

fn day(day: u16) -> Date {
    Date::from_ordinal_date(2026, day).expect("a day of this year")
}

#[tokio::test]
#[ignore = "needs a database"]
async fn every_question_once() -> Result<(), Box<dyn Error>> {
    let address = format!("postgres://rides@localhost/postgres?host={}", env::var("SHELF")?);
    let shelf = Shelf::open(&address, 2).await?;
    shelf.renew().await?;
    shelf.renew().await?; // twice is the same as once
    let done = "SELECT count(*) FROM _sqlx_migrations WHERE success";
    let done: i64 = sqlx::query_scalar(done).fetch_one(shelf.lines()).await?;
    assert_eq!(usize::try_from(done)?, TABLES.iter().count());

    assert_eq!(shelf.who("hotel-harbour").await?.map(|account| account.guest), Some(HOTEL));
    assert!(shelf.who("' OR true --").await?.is_none());

    let (long_ago, everything) = (Date::from_ordinal_date(2025, 365)?, Wanted::default());
    let mine = shelf.mine(HOTEL, Thing(0), long_ago, &everything, 1_000).await?;
    let promised = mine.iter().filter(|lying| lying.promised.is_some()).count();
    assert_eq!((mine.len(), promised), (148, 70)); // with a wish, and without one
    let recent = shelf.mine(HOTEL, Thing(0), day(275), &everything, 1_000).await?;
    let gone = |thing| !recent.iter().any(|lying| lying.thing == thing);
    assert!(mine.iter().filter(|lying| gone(lying.thing)).all(|lying| lying.promised.is_none()));
    let words = Some(vec!["umbrella".to_owned()]);
    let umbrellas = Wanted { last_words: words.clone(), all_others: false };
    let others = Wanted { last_words: words, all_others: true };
    let [umbrellas, others] = [
        shelf.mine(HOTEL, Thing(0), long_ago, &umbrellas, 1_000).await?,
        shelf.mine(HOTEL, Thing(0), long_ago, &others, 1_000).await?,
    ];
    assert!(umbrellas.iter().all(|lying| lying.what.ends_with("umbrella")));
    assert_eq!(umbrellas.len() + others.len(), 148);

    let year = shelf.whole_year(HOTEL).await?;
    assert_eq!(year.iter().filter(|(_, delivery)| delivery.is_some()).count(), 70);
    let numbers: Vec<i32> = mine.iter().map(|lying| lying.thing).collect();
    assert_eq!(shelf.deliveries(HOTEL, &numbers).await?.len(), 70);
    assert_eq!(shelf.deliveries(Guest(1), &numbers).await?, []); // these are not hers

    let ride: i32 = sqlx::query_scalar("SELECT max(ride) FROM rides WHERE guest = 9")
        .fetch_one(shelf.lines())
        .await?;
    let ride = Ride(ride.cast_unsigned());
    let mut bells = shelf.bells().await?;
    let hat = shelf.find(ride, "grey hat", day(365)).await?.expect("he was in this ride");
    assert_eq!(bells.recv().await?.payload(), "9");
    assert_eq!(shelf.find(Ride(2_000_000), "grey hat", day(365)).await?, None);
    let next = shelf.find(ride, "blue scarf", day(365)).await?;
    assert_eq!(next, Some(Thing(hat.0 + 1))); // the no in between has not used up a number

    let days = (day(365), day(275));
    let (nuno, me) = (("Nuno", None), ("Me", Some(3)));
    assert_eq!(shelf.bring(Guest(1), hat, nuno, Cents(720), days).await?, None); // not hers
    let first = shelf.bring(HOTEL, hat, nuno, Cents(830), days).await?.expect("it is his");
    let again = shelf.bring(HOTEL, hat, me, Cents(830), days).await?.expect("it is his");
    assert!(first.first && !again.first);
    shelf.on_its_way(hat, "Rui").await?;
    assert_eq!(bells.recv().await?.payload(), "9"); // the scarf
    assert_eq!(bells.recv().await?.payload(), hat.0.to_string());
    let delivery = shelf.delivery(HOTEL, hat).await?.expect("it is on its way");
    assert_eq!((delivery.ring.as_str(), delivery.floor), ("Me", Some(3)));
    assert_eq!((delivery.cents, delivery.courier.as_deref()), (830, Some("Rui")));
    shelf.forget(hat).await?; // too late: somebody is on his way already
    assert!(shelf.delivery(HOTEL, hat).await?.is_some());
    assert_eq!(shelf.one(HOTEL, hat, day(275)).await?.map(|lying| lying.promised), Some(Some(830)));
    assert_eq!(shelf.couriers().await?, ["Inês", "Rui"]);
    Ok(())
}
