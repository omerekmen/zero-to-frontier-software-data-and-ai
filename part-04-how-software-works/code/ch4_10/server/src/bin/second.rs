//! The same server for more than one visitor. Usage: second one|threads|pool

use server::rides::price;
use std::io::{self, BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::thread;
use threads::pool::Pool;

const LONGEST: u64 = 100; // bytes in a line

/// Belongs to one visitor, and waits whenever the visitor waits.
fn serve(visitor: TcpStream) -> io::Result<()> {
    let mut out = visitor.try_clone()?;
    let mut visitor = BufReader::new(visitor);
    loop {
        let mut question = String::new();
        visitor.by_ref().take(LONGEST).read_line(&mut question)?;
        if !question.ends_with('\n') {
            return Ok(()); // the visitor has left, or the line is too long
        }
        let cents = question.trim().split_once(' ').and_then(|(city, km)| price(city, km));
        match cents {
            Some(cents) => writeln!(out, "{cents} cents")?,
            None => writeln!(out, "Rides cannot offer this ride")?,
        }
    }
}

fn main() -> io::Result<()> {
    let door = TcpListener::bind("127.0.0.1:8000")?;
    let pool = Pool::new(4, 100);
    let kind = std::env::args().nth(1).expect("Usage: second one|threads|pool");
    for visitor in door.incoming() {
        let visitor = visitor?;
        let work = move || {
            if let Err(error) = serve(visitor) {
                eprintln!("a visitor has gone: {error}");
            }
        };
        match kind.as_str() {
            "one" => work(),
            "threads" => _ = thread::spawn(work),
            _ => pool.run(work),
        }
    }
    Ok(())
}
