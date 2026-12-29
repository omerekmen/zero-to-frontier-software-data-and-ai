//! `tower FOLDER MICROSECONDS` builds a tower in front of a database, for programs in all languages.
//!
//! It says its port. Then, after every line on its keyboard, it says what it has seen since the last
//! time: lines, flights, bytes there, bytes back.

use std::path::Path;
use std::time::Duration;
use std::{env, io};
use tower::{Count, Tower};

fn main() -> io::Result<()> {
    let args: Vec<String> = env::args().skip(1).collect();
    let [folder, way] = args.as_slice() else {
        return Err(io::Error::other("tower FOLDER MICROSECONDS"));
    };
    let way = Duration::from_micros(way.parse().map_err(io::Error::other)?);
    let tower = Tower::open(Path::new(folder), way)?;
    println!("{}", tower.port());
    for _ in io::stdin().lines() {
        let Count { lines, flights, there, back } = tower.count();
        println!("{lines} {flights} {there} {back}");
    }
    Ok(())
}
