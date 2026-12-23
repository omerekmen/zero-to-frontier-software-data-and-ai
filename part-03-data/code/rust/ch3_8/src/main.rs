//! Read the ride events written by ch3_8_streaming.py, run the stream processor, and time it.

use std::collections::HashMap;
use std::fs;
use std::time::Instant;

use ch3_8::{Event, run, score};

const WINDOW: i64 = 15 * 60;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let text = fs::read_to_string("../../python/data/events.csv")?;
    let mut stream = Vec::new();
    for line in text.lines().skip(1) {
        let v: Vec<i64> = line.split(',').map(str::parse).collect::<Result<_, _>>()?;
        stream.push(Event {
            arrival: v[0],
            time: v[1],
            city: v[2] as usize,
            cents: v[3],
        });
    }
    let mut truth: HashMap<(i64, usize), (u32, i64)> = HashMap::new();
    for e in &stream {
        let t = truth
            .entry((e.time - e.time.rem_euclid(WINDOW), e.city))
            .or_default();
        t.0 += 1;
        t.1 += e.cents;
    }
    println!(
        "{} events, {} windows in the batch answer",
        stream.len(),
        truth.len()
    );
    println!("   allowed delay   late, dropped   windows exactly right   median wait");
    let mut ms = Vec::new();
    for allowed in [0, 10, 60, 300, 1800, 3 * 3600] {
        let start = Instant::now();
        let (results, late) = run(&stream, WINDOW, allowed);
        ms.push(start.elapsed().as_secs_f64() * 1e3);
        let (right, wait) = score(&results, &truth, WINDOW);
        let label = if allowed >= 60 {
            format!("{} min", allowed / 60)
        } else {
            format!("{allowed} s")
        };
        let late_pct = late as f64 / stream.len() as f64 * 100.0;
        println!(
            "   {label:<15} {late_pct:>11.2}% {:>19.1}% {wait:>12.0} s",
            right * 100.0
        );
    }
    let mean = ms.iter().sum::<f64>() / ms.len() as f64;
    let millions = stream.len() as f64 / mean / 1e3;
    println!("Rust: {mean:.1} ms per pass, {millions:.1} million events per second");
    Ok(())
}
