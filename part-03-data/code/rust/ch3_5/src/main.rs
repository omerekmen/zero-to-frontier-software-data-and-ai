//! Hash the 2,000 zone names into 256 and 4,096 columns and write them out for the Python cross-check.

use std::fs::File;
use std::io::{BufWriter, Write};
use std::time::Instant;

use ch3_5::hashed_column;

fn main() -> std::io::Result<()> {
    let start = Instant::now();
    let mut out = BufWriter::new(File::create("../../python/data/hash_rust.csv")?);
    writeln!(out, "zone,col_256,col_4096,sign")?;
    let mut used = std::collections::HashSet::new();
    for i in 0..2000 {
        let name = format!("Z{i:04}");
        let (c256, sign) = hashed_column(&name, 256);
        let (c4096, _) = hashed_column(&name, 4096);
        used.insert(c4096);
        writeln!(out, "{name},{c256},{c4096},{sign}")?;
    }
    out.flush()?;
    println!(
        "2,000 zones into 4,096 columns: {} columns used, {} zones landed in a column already taken",
        used.len(),
        2000 - used.len()
    );
    // Speed: build and hash a million names, as a feature pipeline would
    let t = Instant::now();
    let mut checksum: u64 = 0;
    for i in 0..1_000_000 {
        checksum += u64::from(hashed_column(&format!("zone={i}"), 1 << 20).0);
    }
    println!(
        "1,000,000 names hashed in {:.1} ms (checksum {checksum})",
        t.elapsed().as_secs_f64() * 1e3
    );
    println!("total {:.1} ms", start.elapsed().as_secs_f64() * 1e3);
    Ok(())
}
