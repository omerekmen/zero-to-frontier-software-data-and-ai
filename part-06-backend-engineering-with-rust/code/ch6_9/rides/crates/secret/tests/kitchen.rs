//! What a house promises to everybody who has a password there.

use secret::{Fits, Full, Kitchen, as_in_the_old_list, rescue};
use std::time::Instant;

const PEPPER: &[u8] = b"stands in another place than the table";
const GOOD: &str = "a grey hat and 14 oranges";

#[tokio::test]
async fn the_right_one_fits_and_nothing_else() {
    let kitchen = Kitchen::new(PEPPER);
    let kept = kitchen.new_password(GOOD).await.expect("a stove");
    assert!(kept.starts_with("$argon2id$v=19$m=19456,t=2,p=1$"));
    assert_eq!(kitchen.fits(GOOD, Some(&kept)).await, Ok(Fits::Yes));
    assert_eq!(kitchen.fits("a grey hat and 15 oranges", Some(&kept)).await, Ok(Fits::No));
    assert_eq!(kitchen.fits(GOOD, Some("something that is broken")).await, Ok(Fits::No));
    // Two people with the same password: nobody can see it.
    assert_ne!(kept, kitchen.new_password(GOOD).await.expect("a stove"));
    // Somebody has our table, but not the pepper.
    let thief = Kitchen::new(b"salt?");
    assert_eq!(thief.fits(GOOD, Some(&kept)).await, Ok(Fits::No));
}

#[tokio::test]
async fn the_old_list_gets_better_without_anybody_noticing_it() {
    let kitchen = Kitchen::new(PEPPER);
    let old = as_in_the_old_list(GOOD);
    let kept = rescue(PEPPER, &old); // at once, and for all colleagues
    assert!(!kept.contains(&old));
    assert_eq!(kitchen.fits(&old, Some(&kept)).await, Ok(Fits::No)); // what the thief has read
    let Ok(Fits::YesAndKeep(new)) = kitchen.fits(GOOD, Some(&kept)).await else {
        panic!("he does not come in")
    };
    assert!(new.starts_with("$argon2id$"));
    assert_eq!(kitchen.fits(GOOD, Some(&new)).await, Ok(Fits::Yes));
}

#[tokio::test]
async fn a_name_that_we_do_not_know_takes_as_long() {
    let kitchen = Kitchen::new(PEPPER);
    let kept = kitchen.new_password(GOOD).await.expect("a stove");
    let (mut known, mut unknown) = (0.0, 0.0);
    for _ in 0..10 {
        let start = Instant::now();
        assert_eq!(kitchen.fits("wrong", Some(&kept)).await, Ok(Fits::No));
        known += start.elapsed().as_secs_f64();
        let start = Instant::now();
        assert_eq!(kitchen.fits("nobody has this password", None).await, Ok(Fits::No));
        unknown += start.elapsed().as_secs_f64();
    }
    assert!((0.5..2.0).contains(&(known / unknown)), "{known} and {unknown}");
}

#[tokio::test]
async fn whoever_sends_a_thousand_passwords_does_not_fill_our_memory() {
    let kitchen = Kitchen::new(PEPPER);
    let many = (0..1_000).map(|_| {
        let kitchen = kitchen.clone();
        tokio::spawn(async move { kitchen.fits("wrong", None).await })
    });
    let (mut no, mut full) = (0, 0);
    for one in many.collect::<Vec<_>>() {
        match one.await.expect("nobody falls") {
            Ok(_) => no += 1,
            Err(Full) => full += 1,
        }
    }
    assert_eq!((no, full), (34, 966));
}
