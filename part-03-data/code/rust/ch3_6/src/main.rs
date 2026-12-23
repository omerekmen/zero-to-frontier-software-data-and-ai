//! Split 1,100,000 ride ids by hash, write the first 10,000 for the Python cross-check, and time it.

use std::fs::File;
use std::io::{BufWriter, Write};
use std::time::Instant;

use ch3_6::in_test;

const SEED: u32 = 36;
const TEST_PER_10000: u32 = 2000;

fn main() -> std::io::Result<()> {
    let mut out = BufWriter::new(File::create("../../python/data/split_rust.csv")?);
    writeln!(out, "key,test")?;
    for k in 0..10_000 {
        writeln!(
            out,
            "{k},{}",
            u8::from(in_test(&k.to_string(), SEED, TEST_PER_10000))
        )?;
    }
    out.flush()?;
    let start = Instant::now();
    let mut first_million = 0;
    let mut all = 0;
    for k in 0..1_100_000u32 {
        if in_test(&k.to_string(), SEED, TEST_PER_10000) {
            all += 1;
            if k < 1_000_000 {
                first_million += 1;
            }
        }
    }
    let ms = start.elapsed().as_secs_f64() * 1e3;
    println!("test keys among the first 1,000,000: {first_million}");
    println!("test keys among all 1,100,000: {all}");
    println!("1,100,000 keys split in {ms:.1} ms");
    Ok(())
}
