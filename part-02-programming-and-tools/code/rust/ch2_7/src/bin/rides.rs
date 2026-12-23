//! Chapter 2.7: load the million rides of chapter 2.4, with errors handled as values.

use ch2_7::rides::{ParseError, Ride, load, mean_fare_by_city};
use std::time::Instant;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    // 1. Parse the whole CSV; `?` returns early if the file cannot be read
    let t0 = Instant::now();
    let (rides, bad) = load("../../python/data/rides.csv")?;
    let secs = t0.elapsed().as_secs_f64();
    println!(
        "1. parsed {} rides ({bad} bad lines) in {secs:.2} s",
        rides.len()
    );

    // 2. Aggregate with a HashMap
    let t0 = Instant::now();
    let by_city = mean_fare_by_city(&rides);
    let ms = t0.elapsed().as_secs_f64() * 1000.0;
    for (city, mean, n) in &by_city {
        println!("2. {city:<9} {n:>7} rides, mean fare {mean:.2}");
    }
    println!("   aggregation took {ms:.1} ms");

    // 3. Options: missing ratings are None, not a magic number
    let rated: Vec<u8> = rides.iter().filter_map(|r| r.rating).collect();
    let mean_rating = rated.iter().map(|&r| r as f64).sum::<f64>() / rated.len() as f64;
    println!(
        "3. {} rides rated, mean rating {mean_rating:.4}",
        rated.len()
    );

    // 4. A malformed line becomes an error value we can inspect
    let err = "7,Faro,2026-01-01 00:00:00,two,9.0,5.0,card,4".parse::<Ride>();
    if let Err(e @ ParseError::BadNumber { .. }) = &err {
        println!("4. rejected: {e}");
    }
    Ok(())
}
