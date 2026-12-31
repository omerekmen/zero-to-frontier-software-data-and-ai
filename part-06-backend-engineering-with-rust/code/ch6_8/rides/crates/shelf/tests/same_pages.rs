//! All pages of a guest come out of one single note. They have to be the same that PostgreSQL gives.
//! `shelf.py` from chapter 6.6 opens the year for this test.

use shelf::{Date, Lying, Shelf, Wanted};
use std::env;
use words::{Guest, Thing};

#[tokio::test]
#[ignore = "needs a database"]
async fn our_note_and_postgresql_say_the_same() {
    let folder = env::var("SHELF").expect("please start this with shelf.py");
    let address = format!("postgres://rides@localhost/postgres?host={folder}");
    let old = old::Shelf::open(&address, 2).await.expect("a database");
    let new = Shelf::open(&address, 2).await.expect("a database"); // one of them only listens
    new.renew().await.expect("the bells");
    let _bells = new.bells().await.expect("somebody listens");
    new.wake_up();

    let words = |words: &[&str]| Some(words.iter().map(|&word| word.to_owned()).collect());
    let wishes = [
        Wanted::default(),
        Wanted { last_words: words(&["umbrella"]), all_others: false },
        Wanted { last_words: words(&["key", "keys", "glove"]), all_others: false },
        Wanted { last_words: words(&["umbrella", "wallet", "hat"]), all_others: true },
    ];
    let day = |day| Date::from_ordinal_date(2026, day).expect("a day");
    let (mut pages, mut things) = (0, 0);
    for guest in (1..=300).map(Guest) {
        for since in [day(1), day(180), day(275), day(365)] {
            for wanted in &wishes {
                for most in [1, 7, 1_000] {
                    let mut after = Thing(0);
                    loop {
                        let left = old.mine(guest, after, since, wanted, most).await.expect("rows");
                        let right =
                            new.mine(guest, after, since, wanted, most).await.expect("rows");
                        assert_eq!(left, right, "{guest:?} {after:?} {since} {wanted:?} {most}");
                        pages += 1;
                        let Some(Lying { thing, .. }) = left.last() else { break };
                        after = Thing(thing.cast_unsigned());
                    }
                }
            }
            for lying in old.mine(guest, Thing(0), day(1), &wishes[0], 1_000).await.expect("rows") {
                let thing = Thing(lying.thing.cast_unsigned());
                for whose in [guest, Guest(guest.0 + 1)] {
                    let left = old.one(whose, thing, since).await.expect("a row");
                    assert_eq!(left, new.one(whose, thing, since).await.expect("a row"));
                    things += 1;
                }
            }
        }
    }
    assert_eq!(new.remembered().1, 301);
    println!("{pages} pages and {things} things are the same");
}
