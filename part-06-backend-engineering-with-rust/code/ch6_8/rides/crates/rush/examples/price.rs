//! The page of the hotel: 148 things. What does it cost to look at it once, and where does it lie?

use notes::Notes;
use old::{Delivery, Lying, Shelf};
use redis::AsyncCommands;
use redis::aio::MultiplexedConnection;
use rush::{at_work, board, shelf};
use serde::{Deserialize, Serialize};
use std::error::Error;
use std::hint::black_box;
use std::sync::Arc;
use std::time::{Duration, Instant};
use talk::Line;
use tokio::task::JoinSet;
use words::Guest;

const HOTEL: Guest = Guest(9);
const TIMES: u32 = 2_000;

/// One line of the page, as it stands in Redis.
#[derive(Serialize, Deserialize)]
struct Thing {
    thing: i32,
    what: String,
    day: i32,
    ring: Option<String>,
    floor: Option<i32>,
    cents: Option<i32>,
    courier: Option<String>,
}

impl From<(Lying, Option<Delivery>)> for Thing {
    fn from((lying, wish): (Lying, Option<Delivery>)) -> Self {
        let Lying { thing, what, day, .. } = lying;
        let day = day.to_julian_day();
        let (ring, floor, cents, courier) = wish.map_or((None, None, None, None), |wish| {
            (Some(wish.ring), wish.floor, Some(wish.cents), wish.courier)
        });
        Self { thing, what, day, ring, floor, cents, courier }
    }
}

/// Microseconds for each look: how long did we wait, and how long did this process work?
struct Price(f64, Option<f64>);

/// Asks many times, one after the other.
async fn price<F: Future>(process: Option<i32>, ask: impl Fn() -> F) -> Price {
    let work = || process.and_then(|process| at_work(process).ok());
    let each = |time: Duration| time.as_secs_f64() * 1e6 / f64::from(TIMES);
    let (before, begin) = (work(), Instant::now());
    for _ in 0..TIMES {
        black_box(ask().await);
    }
    let waited = each(begin.elapsed());
    Price(waited, work().zip(before).map(|(after, before)| each(after - before)))
}

/// A hundred people on one line, and each one asks again as soon as he has his answer.
async fn crowd(line: &MultiplexedConnection, process: Option<i32>) -> Price {
    let work = || process.and_then(|process| at_work(process).ok());
    let (before, begin, mut people) = (work(), Instant::now(), JoinSet::new());
    let each = |time: Duration| time.as_secs_f64() * 1e6 / f64::from(100 * TIMES);
    for _ in 0..100 {
        let mut line = line.clone();
        people.spawn(async move {
            for _ in 0..TIMES {
                let page: Result<Vec<u8>, _> = line.get("hotel").await;
                black_box(page.map(|page| page.len()).unwrap_or_default());
            }
        });
    }
    people.join_all().await;
    let waited = each(begin.elapsed());
    Price(waited, work().zip(before).map(|(after, before)| each(after - before)))
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let (shelf, door) = (Shelf::open(&shelf()?, 1).await?, board()?);
    let server: i32 =
        sqlx::query_scalar("SELECT pg_backend_pid()").fetch_one(shelf.lines()).await?;
    let client = redis::Client::open(format!("redis+unix://{}", door.display()))?;
    let mut line = client.get_multiplexed_async_connection().await?;
    let by_hand = Line::open(&door).await?;
    let redis = std::env::var("BOARD_PROCESS").ok().and_then(|n| n.parse().ok());

    let look = async || -> Result<Vec<Thing>, old::Fault> {
        Ok(shelf.whole_year(HOTEL).await?.into_iter().map(Thing::from).collect())
    };
    let page = look().await?;
    let text = serde_json::to_string(&page)?;
    let _: () = line.set("hotel", &text).await?;
    let notes = Notes::new(1_000, Duration::from_mins(10));
    notes.keep(notes.heard(), HOTEL.0, Arc::new(page));
    println!("the page of the hotel has {} things, and its text {} bytes\n", 148, text.len());

    let rows = [
        ("PostgreSQL puts it together", price(Some(server), &look).await),
        (
            "Redis has the text, and we read it",
            price(redis, || async {
                let text: Vec<u8> = line.clone().get("hotel").await.unwrap_or_default();
                serde_json::from_slice::<Vec<Thing>>(&text).map(|page| page.len()).ok()
            })
            .await,
        ),
        (
            "Redis has the text, and we only hand it on",
            price(redis, || async { line.clone().get::<_, Vec<u8>>("hotel").await.ok() }).await,
        ),
        (
            "the same, with our line by hand",
            price(redis, || async { by_hand.ask(&[b"GET", b"hotel"]).await.ok() }).await,
        ),
        ("the same, a hundred people on one line", crowd(&line, redis).await),
        ("a note on our own desk", price(None, || async { notes.get(&HOTEL.0) }).await),
    ];
    println!("{:46}{:>12}{:>18}", "microseconds for one look", "we wait", "the server works");
    for (name, Price(waited, worked)) in rows {
        let worked = worked.map_or_else(String::new, |worked| format!("{worked:.1}"));
        println!("{}", format!("{name:46}{waited:>12.2}{worked:>18}").trim_end());
    }
    Ok(())
}
