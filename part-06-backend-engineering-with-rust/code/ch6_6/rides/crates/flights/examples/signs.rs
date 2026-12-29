//! One question and its answer, sign by sign. Then the same question from somebody who wants more
//! than is good for us, and many questions in one flight.

use flights::folder;
use line::{Line, Place, letters};
use std::error::Error;
use std::time::Duration;
use tower::Tower;

const FAR: &str = "SELECT metres FROM guests WHERE badge = $1";

fn main() -> Result<(), Box<dyn Error>> {
    println!("{FAR}\n    $1 = ana-17\n");
    let mut rest = letters((FAR, &["ana-17"])).into_iter().peekable();
    while let Some(kind) = rest.next() {
        let size: Vec<u8> = rest.by_ref().take(4).collect();
        let long = u32::from_be_bytes(size.clone().try_into().unwrap_or_default());
        let inside: Vec<u8> = rest.by_ref().take(long as usize - 4).collect();
        println!("{}  {} {}", char::from(kind), hex(&size), show(&inside));
    }
    let folder = folder()?;
    let tower = Tower::open(&folder, Duration::ZERO)?;
    let mut line = Line::open(&Place::Port(tower.port()))?;
    println!("\nto open a line: {:?}", tower.count());
    println!("ana-17: {:?}", line.ask(FAR, &["ana-17"])?);
    println!("one question: {:?}", tower.count());
    let greedy = "' OR true --";
    println!("{greedy}: {:?}", line.ask(FAR, &[greedy])?);
    println!("glued together by hand: {}", FAR.replace("$1", &format!("'{greedy}'")));
    let _ = tower.count();
    let questions = [(FAR, &["ana-17"][..]); 100];
    println!("100 questions, {} answers", line.ask_all(&questions)?.len());
    println!("all at once: {:?}", tower.count());
    Ok(())
}

fn hex(signs: &[u8]) -> String {
    signs.iter().map(|sign| format!("{sign:02x}")).collect::<Vec<_>>().join(" ")
}

/// Words stay words, and everything else is a number.
fn show(signs: &[u8]) -> String {
    let words = |sign: &u8| (b' '..=b'~').contains(sign);
    let parts = signs.chunk_by(|a, b| words(a) == words(b));
    parts
        .map(|part| if words(&part[0]) { String::from_utf8_lossy(part).into() } else { hex(part) })
        .collect::<Vec<_>>()
        .join(" ")
}
