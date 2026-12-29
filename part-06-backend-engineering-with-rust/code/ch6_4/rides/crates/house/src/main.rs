//! `house server FOLDER PORT DAY [BANK]` opens the house. While it is open, somebody can type what
//! was found in a car, such as `21 grey hat`: the number of the ride, and what it is.
//!
//! `house paper` only shows what we promise.

use city::{Bank, Couriers};
use office::Office;
use std::path::Path;
use std::sync::Arc;
use std::time::Duration;
use std::{env, io, thread};
use tokio::net::TcpListener;
use tokio::runtime::Handle;
use words::{Day, Ride, Thing};

#[tokio::main]
async fn main() -> io::Result<()> {
    let args: Vec<String> = env::args().skip(1).collect();
    let args: Vec<&str> = args.iter().map(String::as_str).collect();
    let (folder, port, day, bank) = match args.as_slice() {
        ["paper"] => {
            println!("{:#}", rest::pages().1);
            return Ok(());
        }
        ["server", folder, port, day] => (folder, port, day, "250"),
        ["server", folder, port, day, bank] => (folder, port, day, *bank),
        _ => return Err(io::Error::other("server FOLDER PORT DAY [BANK], or: paper")),
    };
    let number = |word: &str| word.parse::<u32>().map_err(io::Error::other);
    let port = u16::try_from(number(port)?).map_err(io::Error::other)?;
    let bank = Bank::new(Duration::from_millis(number(bank)?.into()));
    let couriers = Couriers::new(Duration::from_millis(90), usize::MAX);
    let office = Office::open(Path::new(folder), Day(number(day)?), bank, couriers)?;
    let door = TcpListener::bind(("127.0.0.1", port)).await?;
    println!("open at {}", door.local_addr()?);
    let office = Arc::new(office);
    listen_to_the_keys(Arc::clone(&office));
    house::welcome(&office, door).await;
    println!("everybody has gone home");
    Ok(())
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
