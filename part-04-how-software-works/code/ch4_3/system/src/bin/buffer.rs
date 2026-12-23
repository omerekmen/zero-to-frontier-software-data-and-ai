//! Writes a million lines into a file, in three ways. How often does the program ask the kernel?

use std::fs::{File, remove_file};
use std::io::{BufWriter, Write};
use std::time::Instant;

const LINES: u32 = 1_000_000;

fn write_lines(mut to: impl Write) {
    for ride in 0..LINES {
        writeln!(to, "ride {ride}: 610 cents").unwrap();
    }
    to.flush().unwrap();
}

fn main() {
    let which = std::env::args().nth(1).unwrap_or_default();
    let start = Instant::now();
    let file = File::create("rides.tmp").unwrap();
    match which.as_str() {
        "direct" => write_lines(file),
        "buffer" => write_lines(BufWriter::new(file)),
        "large" => write_lines(BufWriter::with_capacity(1 << 20, file)),
        _ => panic!("direct, buffer or large?"),
    }
    let ms = start.elapsed().as_secs_f64() * 1000.0;
    remove_file("rides.tmp").unwrap();
    println!("{which:8}{ms:8.1} ms");
}
