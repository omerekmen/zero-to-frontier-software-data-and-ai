//! Chapter 3.3: clean the dirty rides in Rust and check the report against the Python pipeline's.

use ch3_3::{Report, Ride, Tariffs, clean};
use std::error::Error;
use std::time::Instant;

fn main() -> Result<(), Box<dyn Error>> {
    let t0 = Instant::now();
    let mut tariffs = Tariffs::new();
    for row in csv::Reader::from_path("../../python/data/cities.csv")?.records() {
        let row = row?;
        tariffs.insert(row[0].to_string(), (row[2].parse()?, row[3].parse()?));
    }
    let raw: Vec<Ride> = csv::Reader::from_path("../../python/data/dirty_rides.csv")?
        .deserialize()
        .collect::<Result<_, _>>()?;
    let read = t0.elapsed();
    let (rows, report) = clean(raw, &tariffs)?;
    let cleaned = t0.elapsed() - read;
    let mut w = csv::Writer::from_path("../../python/data/clean_rides_rust.csv")?;
    for r in &rows {
        w.serialize(r)?;
    }
    w.flush()?;

    let python: Report = serde_json::from_str(&std::fs::read_to_string(
        "../../python/data/clean_report.json",
    )?)?;
    println!("{:<30} {:>8} {:>8}", "step", "Rust", "Python");
    for (step, n) in &report {
        let p = python.get(step).copied();
        let mark = if p == Some(*n) { "" } else { "  <- differs" };
        println!(
            "{step:<30} {n:>8} {:>8}{mark}",
            p.map_or("-".to_string(), |v| v.to_string())
        );
    }
    println!("same report as Python: {}", report == python);
    println!(
        "read {:.0} ms, clean {:.0} ms, total with writing {:.0} ms",
        read.as_secs_f64() * 1e3,
        cleaned.as_secs_f64() * 1e3,
        t0.elapsed().as_secs_f64() * 1e3
    );
    Ok(())
}
