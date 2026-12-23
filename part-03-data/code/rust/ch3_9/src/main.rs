//! Read the published hashes from ch3_9_pseudonyms.py and try every Spanish mobile number.

use std::collections::HashSet;
use std::fs;
use std::thread;
use std::time::Instant;

use ch3_9::search;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let text = fs::read_to_string("../../python/data/phone_hashes.txt")?;
    let mut targets = HashSet::new();
    for line in text.lines() {
        let mut d = [0u8; 32];
        for (i, byte) in d.iter_mut().enumerate() {
            *byte = u8::from_str_radix(&line[2 * i..2 * i + 2], 16)?;
        }
        targets.insert(d);
    }
    let (start, end) = (600_000_000u64, 800_000_000u64);
    let threads = thread::available_parallelism()?.get() as u64;
    let step = (end - start).div_ceil(threads);
    let clock = Instant::now();
    let mut found: Vec<u64> = thread::scope(|s| {
        let jobs: Vec<_> = (0..threads)
            .map(|t| {
                let (a, b) = (start + t * step, (start + (t + 1) * step).min(end));
                let targets = &targets;
                s.spawn(move || search(a, b, targets))
            })
            .collect();
        jobs.into_iter().flat_map(|j| j.join().unwrap()).collect()
    });
    let sec = clock.elapsed().as_secs_f64();
    found.sort_unstable();
    let lines: Vec<String> = found.iter().map(|n| n.to_string()).collect();
    fs::write(
        "../../python/data/phones_found_rust.txt",
        lines.join("\n") + "\n",
    )?;
    println!("{} hashes to reverse, {} threads", targets.len(), threads);
    println!(
        "all 200 million numbers in {sec:.1} s, {:.1} million hashes per second",
        (end - start) as f64 / sec / 1e6
    );
    println!("phone numbers recovered: {}", found.len());
    Ok(())
}
