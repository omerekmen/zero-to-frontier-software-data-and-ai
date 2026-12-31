//! `house server DATABASE BOARD PORT DAY [BANK]` opens the house. While it is open, somebody can type
//! what was found in a car, such as `21 grey hat`: the number of the ride, and what it is.
//!
//! `house tables DATABASE` only brings the tables up to date, and `house paper` shows what we
//! promise. The database is an address such as `postgres://rides@localhost/postgres`, the board is a
//! Redis such as `redis://127.0.0.1/`, and the day is one such as `2026-12-12`.
//!
//! Two things come out of the environment, and not out of the line that everybody can see in the list
//! of processes: `PEPPER`, a secret word of at least 32 letters, and `SITE`, the address of our house, such
//! as `https://rides.example`. Without `SITE`, it is `http://rides.localhost` with our port. A third one
//! may stand there: `SLIPS`, a Redis of its own for everything that is good only once. A real house needs
//! it, because Redis may throw away a note when its room is full, but never such a slip (chapter 6.8).

use board::Board;
use city::{Bank, Couriers};
use office::Office;
use porter::{Phone, Porter, Post, Site};
use shelf::{Date, Shelf};
use sqlx::migrate::MigrateError;
use std::error::Error;
use std::sync::Arc;
use std::time::Duration;
use std::{env, io, thread};
use things::KEEP;
use tokio::net::TcpListener;
use tokio::runtime::Handle;
use town::{FRESH, Town, USABLE};
use words::{Ride, Thing};

/// So many lines are enough for one house.
const LINES: u32 = 10;

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let args: Vec<String> = env::args().skip(1).collect();
    let args: Vec<&str> = args.iter().map(String::as_str).collect();
    let (database, board, port, day, bank) = match args.as_slice() {
        ["paper"] => {
            println!("{:#}", rest::pages().1);
            return Ok(());
        }
        ["tables", database] => return Ok(old::Shelf::open(database, 1).await?.renew().await?),
        ["server", database, board, port, day] => (database, board, port, day, "250"),
        ["server", database, board, port, day, bank] => (database, board, port, day, *bank),
        _ => {
            return Err(
                "server DATABASE BOARD PORT DAY [BANK], or: tables DATABASE, or: paper".into()
            );
        }
    };
    let bank = Bank::new(Duration::from_millis(bank.parse()?));
    let couriers = Couriers::new(Duration::from_millis(90), usize::MAX);
    let shelf = old::Shelf::open(database, LINES).await?;
    up_to_date(&shelf).await?;
    let today = day_of(day)?;
    let since = Date::from_julian_day(today.to_julian_day() - i32::try_from(KEEP)?)?;
    let town = Town::new(shelf.lines().clone(), Board::at(board)?, since, (FRESH, USABLE));
    let door = TcpListener::bind(("127.0.0.1", port.parse()?)).await?;
    let site = env::var("SITE")
        .or_else(|_| Ok(format!("http://rides.localhost:{}", door.local_addr()?.port())));
    let site = site.map_err(|why: io::Error| why)?;
    let site = Site::read(&site).ok_or("SITE has to be such as https://rides.example")?;
    let pepper = env::var("PEPPER").ok().filter(|pepper| pepper.len() >= 32);
    let pepper = pepper.ok_or("without a PEPPER of at least 32 letters, we do not open")?;
    let lines = shelf.lines().clone();
    let slips = env::var("SLIPS").unwrap_or_else(|_| (*board).to_owned());
    let porter = Porter::at_work(lines, &slips, site, pepper.as_bytes(), Box::new(Paper)).await?;
    let shelf = Shelf::new(shelf, Arc::clone(&porter));
    let office = Office::open(shelf, today, bank, couriers).await?;
    println!("open at {}", door.local_addr()?);
    listen_to_the_keys(Arc::clone(&office));
    house::welcome(&office, Arc::new(town), porter, door).await;
    println!("everybody has gone home");
    Ok(())
}

/// The tables of the older chapters. If our own ones are there already, they are fine.
async fn up_to_date(shelf: &old::Shelf) -> Result<(), MigrateError> {
    match shelf.renew().await {
        Err(MigrateError::VersionMissing(4)) => Ok(()),
        done => done,
    }
}

/// We have no contract with a telephone company yet. So the messages stand on our screen.
struct Paper;

impl Post for Paper {
    fn send(&self, phone: &Phone, words: &str) {
        println!("to {}: {}", phone.number(), words.trim_end().replace('\n', " | "));
    }
}

/// `2026-12-12` is the twelfth day of December.
fn day_of(day: &str) -> Result<Date, Box<dyn Error>> {
    let [year, month, day] = day.split('-').collect::<Vec<_>>()[..] else {
        return Err("a day such as 2026-12-12, please".into());
    };
    Ok(Date::from_calendar_date(year.parse()?, month.parse::<u8>()?.try_into()?, day.parse()?)?)
}

/// Ben calls, and somebody types it in. The keyboard has a thread of its own, because nobody can
/// interrupt somebody who waits for a key.
fn listen_to_the_keys(office: Arc<Office>) {
    let house = Handle::current();
    thread::spawn(move || {
        for line in io::stdin().lines().map_while(Result::ok) {
            house.block_on(keep(&office, &line));
        }
    });
}

async fn keep(office: &Arc<Office>, line: &str) {
    let (ride, what) = line.trim().split_once(' ').unwrap_or_default();
    let Ok(ride) = ride.parse().map(Ride) else { return println!("which ride?") };
    match office.find(ride, what).await {
        Ok(Thing(number)) => println!("this is number {number}: {what}"),
        Err(no) => println!("we cannot keep this: {no:?}"),
    }
}
