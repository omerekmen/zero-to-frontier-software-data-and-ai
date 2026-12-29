//! The same two doors, and `axum::serve` in front of them. This is enough for both languages on one
//! port. What is missing, `strangers.py` finds out.
//!
//! `short server FOLDER PORT DAY [BANK]`

use city::{Bank, Couriers};
use counter::Counter;
use office::Office;
use std::path::Path;
use std::sync::Arc;
use std::time::Duration;
use std::{env, io};
use tokio::net::TcpListener;
use tokio::sync::watch;
use words::Day;

#[tokio::main]
async fn main() -> io::Result<()> {
    let args: Vec<String> = env::args().collect();
    let [_, _, folder, port, day, ..] = args.as_slice() else {
        return Err(io::Error::other("server FOLDER PORT DAY"));
    };
    let day = Day(day.parse().map_err(io::Error::other)?);
    let couriers = Couriers::new(Duration::from_millis(90), usize::MAX);
    let office =
        Office::open(Path::new(folder), day, Bank::new(Duration::from_millis(5)), couriers)?;
    let (_open, closing) = watch::channel(false);
    let house = house::house(&Arc::new(Counter::new(Arc::new(office), closing)));
    let door = TcpListener::bind(format!("127.0.0.1:{port}")).await?;
    println!("open at {}", door.local_addr()?);
    axum::serve(door, house).await
}
