//! 100,000 guests ask Redis, each one for a page of his own, and always fifty of them at the same
//! time. A few of them hang up before the answer is here. What do all the others get?

use redis::AsyncCommands;
use rush::board;
use std::error::Error;
use std::future::poll_fn;
use std::pin::pin;
use std::sync::Arc;
use std::task::Poll;
use talk::{Answer, Careless, Line};
use tokio::task::JoinSet;

const AT_ONCE: u32 = 50;
const GUESTS: u32 = 100_000;
const HANGS_UP: u32 = 1_000; // every thousandth of them

/// Three ways to share a few lines.
enum Way {
    Box(Careless),
    One(Line),
    Crate(redis::aio::MultiplexedConnection),
}

impl Way {
    /// Which number stands on this page?
    async fn ask(&self, page: &str) -> Option<u32> {
        let words: [&[u8]; 2] = [b"GET", page.as_bytes()];
        let text = match self {
            Self::Box(lines) => lines.ask(&words).await.ok()?,
            Self::One(line) => line.ask(&words).await.ok()?,
            Self::Crate(line) => return line.clone().get(page).await.ok(),
        };
        let Answer::Text(text) = text else { return None };
        str::from_utf8(&text).ok()?.parse().ok()
    }
}

/// Asks, and does not wait for a single moment.
async fn hang_up(ask: impl Future) {
    let mut ask = pin!(ask);
    poll_fn(|now| Poll::Ready(ask.as_mut().poll(now).is_ready())).await;
}

/// So many got their own page, so many the page of somebody else, and so many hung up.
async fn evening(way: Way) -> (u32, u32, u32) {
    let (way, mut rows) = (Arc::new(way), JoinSet::new());
    for first in 0..AT_ONCE {
        let way = Arc::clone(&way);
        rows.spawn(async move {
            let (mut own, mut foreign, mut gone) = (0, 0, 0);
            for guest in (first..GUESTS).step_by(AT_ONCE as usize) {
                let page = format!("guest:{guest}");
                // Every row has its own moment, so that they do not all hang up at once.
                if guest / AT_ONCE % HANGS_UP == first * (HANGS_UP / AT_ONCE) {
                    hang_up(way.ask(&page)).await;
                    gone += 1;
                } else if way.ask(&page).await == Some(guest) {
                    own += 1;
                } else {
                    foreign += 1;
                }
            }
            (own, foreign, gone)
        });
    }
    let all = rows.join_all().await;
    all.into_iter().fold((0, 0, 0), |sum, one| (sum.0 + one.0, sum.1 + one.1, sum.2 + one.2))
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let door = board()?;
    let client = redis::Client::open(format!("redis+unix://{}", door.display()))?;
    let mut line = client.get_multiplexed_async_connection().await?;
    for guest in 0..GUESTS {
        let _: () = line.set(format!("guest:{guest}"), guest).await?;
    }
    let ways = [
        ("a box of lines, and every line goes back", Way::Box(Careless::new(door.clone()))),
        ("one line for everybody, by hand", Way::One(Line::open(&door).await?)),
        ("one line for everybody, with the crate `redis`", Way::Crate(line)),
    ];
    println!("{:48}{:>12}{:>18}{:>10}", "", "own page", "somebody else's", "hung up");
    for (name, way) in ways {
        let (own, foreign, gone) = evening(way).await;
        println!("{name:48}{own:>12}{foreign:>18}{gone:>10}");
    }
    Ok(())
}
