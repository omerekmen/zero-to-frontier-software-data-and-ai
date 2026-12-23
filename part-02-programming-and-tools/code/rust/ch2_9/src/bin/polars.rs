//! Chapter 2.9, layer 3: Polars from Rust. The question of chapter 2.4, asked three ways:
//! ride count and mean fare per city, for card rides over 5 km in March.

use ch2_9::{RIDES, timed_ms};

// With `--features jemalloc`, every allocation in this program goes through jemalloc.
#[cfg(feature = "jemalloc")]
#[global_allocator]
static GLOBAL: tikv_jemallocator::Jemalloc = tikv_jemallocator::Jemalloc;
use polars::prelude::*;
use std::collections::BTreeMap;

fn question(frame: LazyFrame) -> LazyFrame {
    frame
        .filter(
            col("payment")
                .eq(lit("card"))
                .and(col("distance_km").gt(lit(5)))
                .and(col("start").dt().month().eq(lit(3))),
        )
        .group_by([col("city")])
        .agg([
            len().alias("rides"),
            col("fare_eur").mean().alias("mean_fare"),
        ])
        .sort(["city"], Default::default())
}

/// Scan the CSV, letting Polars guess which columns hold dates.
fn scan() -> PolarsResult<LazyFrame> {
    LazyCsvReader::new(PlRefPath::from(RIDES))
        .with_try_parse_dates(true)
        .finish()
}

/// Scan the CSV and parse `start` with the format stated, as chapter 2.4 did.
fn scan_with_format() -> PolarsResult<LazyFrame> {
    let format = StrptimeOptions {
        format: Some("%Y-%m-%d %H:%M:%S".into()),
        ..Default::default()
    };
    Ok(LazyCsvReader::new(PlRefPath::from(RIDES))
        .finish()?
        .with_column(
            col("start")
                .str()
                .to_datetime(None, None, format, lit("raise")),
        ))
}

/// The same question with no library: split each line, keep what matches, add it up.
fn by_hand() -> std::io::Result<BTreeMap<String, (u32, f64)>> {
    let text = std::fs::read_to_string(RIDES)?;
    let mut out: BTreeMap<String, (u32, f64)> = BTreeMap::new();
    for line in text.lines().skip(1) {
        let f: Vec<&str> = line.split(',').collect();
        let (city, start, km, fare, pay) = (f[1], f[2], f[3], f[5], f[6]);
        if pay == "card" && &start[5..7] == "03" && km.parse::<f64>().unwrap_or(0.0) > 5.0 {
            let e = out.entry(city.to_string()).or_default();
            e.0 += 1;
            e.1 += fare.parse::<f64>().unwrap_or(f64::NAN);
        }
    }
    Ok(out)
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let allocator = if cfg!(feature = "jemalloc") {
        "jemalloc"
    } else {
        "system"
    };
    println!("0. allocator: {allocator}");
    println!("1. optimized plan:\n{}", question(scan()?).explain(true)?);
    let df = question(scan()?).collect()?;
    println!("2. result:\n{df}");

    let best = |f: &dyn Fn()| (0..5).map(|_| timed_ms(f).0).fold(f64::INFINITY, f64::min);
    let lazy = best(&|| {
        question(scan().unwrap()).collect().unwrap();
    });
    let formatted = best(&|| {
        question(scan_with_format().unwrap()).collect().unwrap();
    });
    let eager = best(&|| {
        let all = scan().unwrap().collect().unwrap(); // read every column of every row first
        question(all.lazy()).collect().unwrap();
    });
    let hand = best(&|| {
        by_hand().unwrap();
    });
    println!("3. best of 5: lazy {lazy:.0} ms, lazy with the date format {formatted:.0} ms,");
    println!("   read everything then query {eager:.0} ms, by hand {hand:.0} ms");
    let h = by_hand()?;
    let madrid = h.get("Madrid").map(|(n, s)| (*n, s / *n as f64)).unwrap();
    println!(
        "   by hand, Madrid: {} rides, mean fare {:.2}",
        madrid.0, madrid.1
    );
    Ok(())
}
