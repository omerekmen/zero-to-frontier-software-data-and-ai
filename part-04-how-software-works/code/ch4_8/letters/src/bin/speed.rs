//! How long does it take to read the first question of a browser, and to write an answer?

use letters::answer::{Answer, CONTENT_TYPE, Value};
use letters::request::Head;
use std::hint::black_box;
use std::time::Instant;

const ROUNDS: u32 = 1_000_000;

fn measure(name: &str, mut work: impl FnMut()) {
    let start = Instant::now();
    for _ in 0..ROUNDS {
        work();
    }
    println!("{name:28}{:8.0} ns", start.elapsed().as_nanos() as f64 / f64::from(ROUNDS));
}

fn main() {
    let path = std::env::args().nth(1).expect("the file with the question");
    let text = std::fs::read_to_string(path).expect("a text file");
    let question = format!("{}\r\n\r\n", text.trim().replace('\n', "\r\n"));
    let head = Head::read(question.as_bytes()).expect("a good question").expect("all of it");
    println!("{} bytes for {}", question.len(), head.target);
    measure("Rust, read the question", || {
        black_box(Head::read(black_box(question.as_bytes()))).ok();
    });
    let kind = Value::new("application/json").expect("no end of a line");
    let mut out = Vec::new();
    measure("Rust, write an answer", || {
        out.clear();
        let answer = Answer::new(&mut out, 200, "OK").header(CONTENT_TYPE, &kind);
        black_box(answer.body(black_box(b"{\"cents\": 705}"))).ok();
    });
}
