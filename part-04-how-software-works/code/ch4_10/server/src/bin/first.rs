//! The first server: a city and a distance come in, and a price goes out.

use server::rides::price;
use std::io::{self, BufRead, BufReader, Write};
use std::net::{TcpListener, TcpStream};

/// Belongs to one visitor, and waits whenever the visitor waits.
fn serve(visitor: TcpStream) -> io::Result<()> {
    let mut out = visitor.try_clone()?;
    for question in BufReader::new(visitor).lines() {
        let question = question?;
        let cents = question.split_once(' ').and_then(|(city, km)| price(city, km));
        match cents {
            Some(cents) => writeln!(out, "{cents} cents")?,
            None => writeln!(out, "Rides cannot offer this ride")?,
        }
    }
    Ok(())
}

fn main() -> io::Result<()> {
    let door = TcpListener::bind("127.0.0.1:8000")?;
    for visitor in door.incoming() {
        serve(visitor?)?;
    }
    Ok(())
}
