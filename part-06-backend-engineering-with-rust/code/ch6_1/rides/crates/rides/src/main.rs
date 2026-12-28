//! One program with two jobs: `rides server FOLDER PORT DAY` and `rides worker FOLDER`.

use rides::office::Office;
use rides::{server, worker};
use std::error::Error;
use std::net::TcpListener;
use std::path::Path;
use std::time::Duration;
use std::{env, thread};
use words::Day;

fn main() -> Result<(), Box<dyn Error>> {
    let args: Vec<String> = env::args().skip(1).collect();
    match args
        .iter()
        .map(String::as_str)
        .collect::<Vec<_>>()
        .as_slice()
    {
        ["server", folder, port, day] => {
            let office = Office::open(Path::new(folder), Day(day.parse()?))?;
            let door = TcpListener::bind(("127.0.0.1", port.parse()?))?;
            println!("open at {}", door.local_addr()?);
            server::serve(&office, &door);
            Ok(())
        }
        ["worker", folder] => loop {
            let done = worker::once(Path::new(folder))?;
            if done > 0 {
                println!("done={done}");
            }
            thread::sleep(Duration::from_millis(100)); // chapter 6.11 wakes it up instead
        },
        _ => Err("rides server FOLDER PORT DAY, or rides worker FOLDER".into()),
    }
}
