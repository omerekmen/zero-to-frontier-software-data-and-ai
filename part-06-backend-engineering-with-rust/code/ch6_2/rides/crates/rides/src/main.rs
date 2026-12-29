//! `rides server FOLDER PORT DAY [BANK]`: the bank needs 250 milliseconds, if you say nothing else.

use city::{Bank, Couriers};
use rides::office::Office;
use rides::server::{open, serve};
use std::env;
use std::error::Error;
use std::path::Path;
use std::sync::Arc;
use std::time::Duration;
use tokio::signal::unix::{SignalKind, signal};
use words::Day;

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let args: Vec<String> = env::args().skip(1).collect();
    let args: Vec<&str> = args.iter().map(String::as_str).collect();
    let (folder, port, day, bank) = match args.as_slice() {
        ["server", folder, port, day] => (folder, port, day, "250"),
        ["server", folder, port, day, bank] => (folder, port, day, *bank),
        _ => return Err("rides server FOLDER PORT DAY [BANK]".into()),
    };
    let bank = Bank::new(Duration::from_millis(bank.parse()?));
    let couriers = Couriers::new(Duration::from_millis(90), usize::MAX);
    let office = Office::open(Path::new(folder), Day(day.parse()?), bank, couriers)?;
    let door = open(port.parse()?)?;
    println!("open at {}", door.local_addr()?);
    let (mut stop, mut keys) = (signal(SignalKind::terminate())?, signal(SignalKind::interrupt())?);
    let told_to_stop = async {
        tokio::select! {
            _ = stop.recv() => {}, // from the system
            _ = keys.recv() => {}, // Ctrl-C
        }
    };
    serve(Arc::new(office), door, told_to_stop).await;
    println!("everybody has gone home");
    Ok(())
}
