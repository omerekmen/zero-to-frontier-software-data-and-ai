//! Asks a name server as quickly as it can answer: load ADDRESS NAMES SECONDS

use names::dice::Dice;
use names::message::Message;
use std::net::UdpSocket;
use std::time::{Duration, Instant};

const ON_THE_WAY: usize = 64; // so many questions are always open

fn question(number: u16, name: usize) -> Vec<u8> {
    let first = format!("c{name}");
    let mut bytes = number.to_be_bytes().to_vec();
    bytes.extend([0, 0, 0, 1, 0, 0, 0, 0, 0, 0, first.len() as u8]);
    bytes.extend(first.bytes());
    bytes.extend(b"\x07example\0\0\x01\0\x01");
    bytes
}

fn main() -> std::io::Result<()> {
    let arguments: Vec<_> = std::env::args().collect();
    let names: usize = arguments[2].parse().expect("a number");
    let seconds: f64 = arguments[3].parse().expect("a number");
    let line = UdpSocket::bind("127.0.0.1:0")?;
    line.connect(&arguments[1])?;
    line.set_read_timeout(Some(Duration::from_millis(500)))?;
    let mut dice = Dice(47);
    let mut packet = [0; 1232];
    let (mut answers, mut found) = (0_u64, 0_u64);
    for number in 0..ON_THE_WAY {
        line.send(&question(number as u16, dice.below(names)))?;
    }
    let start = Instant::now();
    while start.elapsed().as_secs_f64() < seconds {
        let Ok(length) = line.recv(&mut packet) else { break };
        let answer = Message::read(&packet[..length]).expect("a good answer");
        answers += 1;
        found += answer.records().count() as u64;
        line.send(&question(answer.number, dice.below(names)))?;
    }
    let speed = answers as f64 / start.elapsed().as_secs_f64();
    println!(
        "{speed:.0} answers per second, {:.0} % with an address",
        100.0 * found as f64 / answers as f64
    );
    Ok(())
}
