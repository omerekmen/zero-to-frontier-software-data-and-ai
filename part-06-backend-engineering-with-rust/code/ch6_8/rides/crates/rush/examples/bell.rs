//! Somebody finds something in house one. How long does it take until house two knows it? And what
//! does it cost that the table rings?

use rush::{at_work, middle, shelf, since};
use shelf::{Date, Shelf, Wanted};
use std::error::Error;
use std::time::{Duration, Instant};
use tokio::task::yield_now;
use words::{Guest, Ride, Thing};

const HOTEL: Guest = Guest(9);
const FINDS: u32 = 1_000;

/// How many things does this house know? Afterwards, it has a note.
async fn known(house: &Shelf) -> Result<usize, shelf::Fault> {
    let all = Wanted::default();
    Ok(house.mine(HOTEL, Thing(0), since(), &all, i64::MAX).await?.len())
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let (one, two) = (Shelf::open(&shelf()?, 2).await?, Shelf::open(&shelf()?, 2).await?);
    one.renew().await?;
    two.renew().await?;
    let (mut bells, desk) = (two.bells().await?, two.clone());
    two.wake_up();
    tokio::spawn(async move {
        while let Ok(Some(ring)) = bells.try_recv().await {
            desk.has_changed(ring.payload().parse().ok());
        }
    });
    let ride: i32 = sqlx::query_scalar("SELECT max(ride) FROM rides WHERE guest = 9")
        .fetch_one(one.lines())
        .await?;
    let (ride, day) = (Ride(ride.cast_unsigned()), Date::from_ordinal_date(2026, 365)?);

    let mut late = vec![];
    for _ in 0..FINDS {
        let before = known(&two).await?;
        assert_eq!(two.remembered().1, 1);
        one.find(ride, "grey hat", day).await?;
        let begin = Instant::now(); // house one says that it is done
        while two.remembered().1 > 0 {
            yield_now().await;
        }
        late.push(begin.elapsed());
        assert_eq!(known(&two).await?, before + 1);
    }
    let longest = late.iter().max().map_or(0.0, |late| late.as_secs_f64() * 1e3);
    println!("milliseconds until the note is gone in the other house");
    println!("the middle one {:.3}, the longest one {longest:.3}", middle(late));

    // One line, so that all the work is done by one process.
    let line = Shelf::open(&shelf()?, 1).await?;
    let server: i32 = sqlx::query_scalar("SELECT pg_backend_pid()").fetch_one(line.lines()).await?;
    println!("\n{:36}{:>12}{:>14}", "microseconds for one find", "we wait", "server works");
    for (bells, name) in [("DISABLE", "the table says nothing"), ("ENABLE", "the table rings")] {
        sqlx::query(sqlx::AssertSqlSafe(format!("ALTER TABLE things {bells} TRIGGER things_ring")))
            .execute(line.lines())
            .await?;
        let (mut waits, mut worked) = (vec![], Duration::ZERO);
        for round in 0..2 {
            let before = at_work(server)?;
            waits.clear();
            for _ in 0..5 * FINDS {
                let begin = Instant::now();
                sqlx::query(
                    "INSERT INTO things SELECT max(thing) + 1, $1, $2, 'grey hat' FROM things",
                )
                .bind(ride.0.cast_signed())
                .bind(day)
                .execute(line.lines())
                .await?;
                waits.push(begin.elapsed());
            }
            if round == 1 {
                worked = (at_work(server)? - before) / (5 * FINDS); // the first round is to get warm
            }
        }
        println!("{name:36}{:>12.0}{:>14.0}", middle(waits) * 1e3, worked.as_secs_f64() * 1e6);
    }
    Ok(())
}
