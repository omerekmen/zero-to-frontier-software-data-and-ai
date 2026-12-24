//! How long does it take to read one message?

use names::message::{Message, Value};
use std::hint::black_box;
use std::time::Instant;

const SIGN: &[u8] = include_bytes!("../../samples/sign.bin");

fn measure(title: &str, rounds: u32, work: impl Fn(&[u8]) -> usize) {
    let mut best = f64::INFINITY;
    for _ in 0..5 {
        let start = Instant::now();
        for _ in 0..rounds {
            black_box(work(black_box(SIGN)));
        }
        best = best.min(start.elapsed().as_secs_f64() / f64::from(rounds) * 1e9);
    }
    println!("{title:32}{best:8.0} ns");
}

fn main() {
    measure("Rust, only check it", 2_000_000, |data| Message::read(data).unwrap().number.into());
    measure("Rust, all names as text", 500_000, |data| {
        let message = Message::read(data).unwrap();
        let mut letters = message.name.to_string().len();
        for record in message.records() {
            letters += record.name.to_string().len();
            if let Value::Name(name) = record.value {
                letters += name.to_string().len();
            }
        }
        letters
    });
}
