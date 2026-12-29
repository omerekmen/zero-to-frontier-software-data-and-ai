//! Somebody holds a line in his hand while the bank thinks. What does this do to all others?

use city::Bank;
use flights::{folder, middle, shelf_at};
use line::Place;
use shelf::{Date, Fault, Shelf, Wanted};
use std::error::Error;
use std::time::{Duration, Instant};
use tokio::task::JoinSet;
use tokio::time::sleep_until;
use words::{Cents, Guest, Thing};

const LINES: u32 = 10;
/// So many times a second, somebody wants to have something brought home.
const WISHES: u32 = 60;
/// And so many times a second, somebody only wants to see his list.
const LISTS: u32 = 300;
const SECONDS: u32 = 5;

/// The bank stands in the middle of the transaction. It looks tidy: all of it happens, or nothing.
async fn all_in_one(shelf: &Shelf, bank: &Bank, thing: Thing) -> Result<Duration, Fault> {
    let mut work = shelf.lines().begin().await?;
    let begin = Instant::now();
    let wish =
        "INSERT INTO deliveries (thing, day, ring, cents) VALUES ($1, '2026-12-31', 'Ana', 720)";
    sqlx::query(wish).bind(thing.0.cast_signed()).execute(&mut *work).await?;
    let _hold = bank.hold(thing, Cents(720)).await;
    let done = "UPDATE deliveries SET courier = 'Rui' WHERE thing = $1";
    sqlx::query(done).bind(thing.0.cast_signed()).execute(&mut *work).await?;
    work.commit().await?;
    Ok(begin.elapsed())
}

/// Two short pieces of work. In between, the line lies in the box, and the wish stands in the table.
async fn in_two_pieces(
    shelf: &Shelf,
    bank: &Bank,
    guest: Guest,
    thing: Thing,
) -> Result<Duration, Fault> {
    let begin = Instant::now();
    let days = (day(2026), day(2025));
    shelf.bring(guest, thing, ("Ana", None), Cents(720), days).await?;
    let first = begin.elapsed();
    let _hold = bank.hold(thing, Cents(720)).await;
    let begin = Instant::now();
    shelf.on_its_way(thing, "Rui").await?;
    Ok(first + begin.elapsed())
}

/// The last day of this year.
fn day(year: i32) -> Date {
    Date::from_ordinal_date(year, 365).unwrap_or(Date::MAX)
}

/// How many have got what they wanted? The others have got no line in time. Any other reason is a
/// mistake of this program.
fn done(all: Vec<Result<Duration, Fault>>) -> Result<(Vec<Duration>, usize), Fault> {
    let (mut done, mut home) = (vec![], 0);
    for one in all {
        match one {
            Ok(time) => done.push(time),
            Err(Fault::PoolTimedOut) => home += 1,
            Err(why) => return Err(why),
        }
    }
    Ok((done, home))
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let place = Place::Folder(folder()?);
    let bank = Bank::new(Duration::from_millis(250));
    let free =
        "SELECT thing, guest FROM things JOIN rides USING (ride) LEFT JOIN deliveries USING (thing)
                WHERE deliveries.thing IS NULL ORDER BY thing DESC LIMIT $1";
    let all = shelf_at(&place, 1).await?;
    let all: Vec<(i32, i32)> =
        sqlx::query_as(free).bind(2 * i64::from(WISHES * SECONDS)).fetch_all(all.lines()).await?;
    let mut wishes = all.into_iter();
    println!(
        "{LINES} lines, {WISHES} wishes and {LISTS} lists a second, and a bank that needs 250 ms\n"
    );
    println!(
        "{:<30}{:>8}{:>9}{:>12}{:>8}{:>9}{:>13}",
        "", "wishes", "no line", "in the hand", "lists", "no line", "they take"
    );
    for tidy in [true, false] {
        let shelf = shelf_at(&place, LINES).await?;
        let begin = Instant::now();
        let (mut brought, mut lists) = (JoinSet::new(), JoinSet::new());
        for n in 0..LISTS * SECONDS {
            let due = begin + Duration::from_secs(1) * n / LISTS;
            sleep_until(due.into()).await;
            if n % (LISTS / WISHES) == 0
                && let Some((thing, guest)) = wishes.next()
            {
                let (shelf, bank) = (shelf.clone(), bank.clone());
                let (thing, guest) = (Thing(thing.cast_unsigned()), Guest(guest.cast_unsigned()));
                brought.spawn(async move {
                    if tidy {
                        all_in_one(&shelf, &bank, thing).await
                    } else {
                        in_two_pieces(&shelf, &bank, guest, thing).await
                    }
                });
            }
            let shelf = shelf.clone();
            lists.spawn(async move {
                let begin = Instant::now();
                let guest = Guest(100 + n % 5_000);
                let page = shelf.mine(guest, Thing(0), day(2025), &Wanted::default(), 20).await;
                page.map(|_| begin.elapsed())
            });
        }
        let (held, no_line) = done(brought.join_all().await)?;
        let hand = held.iter().sum::<Duration>().as_secs_f64() / begin.elapsed().as_secs_f64();
        let (seen, sent_home) = done(lists.join_all().await)?;
        let name = if tidy { "the bank in the transaction" } else { "the bank between two pieces" };
        println!(
            "{name:<30}{:>8}{no_line:>9}{hand:>12.1}{:>8}{sent_home:>9}{:>10.1} ms",
            held.len(),
            seen.len(),
            middle(seen.clone()),
        );
    }
    Ok(())
}
