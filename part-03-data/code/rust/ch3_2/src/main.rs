//! Chapter 3.2: read Parquet from Rust: the metadata, two columns out of eight, and only the row groups needed.

use ch3_2::{Totals, fares_by_city, row_groups_containing};
use parquet::arrow::arrow_reader::ParquetRecordBatchReaderBuilder;
use std::error::Error;
use std::fs::File;
use std::time::Instant;

/// Milliseconds for the fastest and slowest of four runs.
fn timed(
    mut f: impl FnMut() -> Result<Totals, Box<dyn Error>>,
) -> Result<(f64, f64), Box<dyn Error>> {
    let mut times = Vec::new();
    for _ in 0..4 {
        let t0 = Instant::now();
        f()?;
        times.push(t0.elapsed().as_secs_f64() * 1000.0);
    }
    let lo = times.iter().copied().fold(f64::MAX, f64::min);
    Ok((lo, times.iter().copied().fold(0.0, f64::max)))
}

fn main() -> Result<(), Box<dyn Error>> {
    let path = "../../python/data/rides.parquet";
    let meta = ParquetRecordBatchReaderBuilder::try_new(File::open(path)?)?
        .metadata()
        .clone();
    println!(
        "1. {path}: {} rows in {} row group(s), written by {}",
        meta.file_metadata().num_rows(),
        meta.num_row_groups(),
        meta.file_metadata().created_by().unwrap_or("?")
    );
    for col in meta.row_group(0).columns() {
        println!(
            "   {:<13} {:<7} {:>9} bytes stored, {:>9} before compression",
            col.column_path().string(),
            format!("{:?}", col.compression()),
            col.compressed_size(),
            col.uncompressed_size()
        );
    }

    let two = ["city", "fare_eur"];
    let all = [
        "ride_id",
        "city",
        "start",
        "distance_km",
        "duration_min",
        "fare_eur",
        "payment",
        "rating",
    ];
    println!("2. mean fare by city, from two of the eight columns:");
    for (city, (sum, n)) in fares_by_city(File::open(path)?, &two, None)? {
        println!("   {city:<9} {n:>7} rides, mean {:.4}", sum / n as f64);
    }
    let (lo, hi) = timed(|| fares_by_city(File::open(path)?, &two, None))?;
    println!("   two columns:    {lo:6.1} to {hi:6.1} ms (4 runs)");
    let (lo, hi) = timed(|| fares_by_city(File::open(path)?, &all, None))?;
    println!("   all columns:    {lo:6.1} to {hi:6.1} ms (4 runs)");

    let sorted = "../../python/data/rides_sorted_by_city.parquet";
    let meta = ParquetRecordBatchReaderBuilder::try_new(File::open(sorted)?)?
        .metadata()
        .clone();
    let wanted = row_groups_containing(&meta, "city", "Seville");
    let t = fares_by_city(File::open(sorted)?, &two, Some(wanted.clone()))?;
    let (sum, n) = t.get("Seville").ok_or("no Seville rows")?;
    println!(
        "3. sorted file: read row groups {wanted:?} of {}; Seville {n} rides, mean {:.4}",
        meta.num_row_groups(),
        sum / *n as f64
    );
    let (lo, hi) = timed(|| fares_by_city(File::open(sorted)?, &two, Some(wanted.clone())))?;
    println!("   two row groups: {lo:6.1} to {hi:6.1} ms (4 runs)");
    Ok(())
}
