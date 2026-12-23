//! Reads a file from the beginning to the end, and says how fast.

use std::fs::File;
use std::io::Read;
use std::time::Instant;

fn main() {
    let mut file = File::open(std::env::args().nth(1).expect("which file?")).unwrap();
    let mut piece = vec![0; 1 << 20];
    let (mut bytes, start) = (0, Instant::now());
    loop {
        match file.read(&mut piece).unwrap() {
            0 => break,
            n => bytes += n,
        }
    }
    let seconds = start.elapsed().as_secs_f64();
    println!(
        "{} MiB in {:6.1} ms: {:5.1} GB/s",
        bytes >> 20,
        seconds * 1e3,
        bytes as f64 / seconds / 1e9
    );
}
