//! Chapter 3.4: summarize a million rides per city in one pass over the CSV, then combine the parts.

use ch3_4::Moments;
use std::collections::BTreeMap;
use std::error::Error;
use std::time::Instant;

fn main() -> Result<(), Box<dyn Error>> {
    let t0 = Instant::now();
    let mut reader = csv::Reader::from_path("../../python/data/rides.csv")?;
    let headers = reader.headers()?.clone();
    let col = |name: &str| {
        headers
            .iter()
            .position(|h| h == name)
            .ok_or(format!("no column {name}"))
    };
    let (city, km) = (col("city")?, col("distance_km")?);
    let mut by_city: BTreeMap<String, Moments> = BTreeMap::new();
    let mut record = csv::StringRecord::new();
    while reader.read_record(&mut record)? {
        let x: f64 = record[km].parse()?;
        match by_city.get_mut(&record[city]) {
            Some(m) => m.push(x),
            None => {
                let mut m = Moments::default();
                m.push(x);
                by_city.insert(record[city].to_string(), m);
            }
        }
    }
    // The whole dataset's moments, from the five cities' moments alone
    let all = by_city
        .values()
        .fold(Moments::default(), |acc, m| acc.merge(m));
    let elapsed = t0.elapsed().as_secs_f64() * 1e3;

    let mut out = csv::Writer::from_path("../../python/data/stats_rust.csv")?;
    out.write_record([
        "city", "n", "mean", "variance", "skewness", "kurtosis", "min", "max",
    ])?;
    println!(
        "{:<9} {:>7} {:>7} {:>8} {:>6} {:>8} {:>5} {:>6}",
        "city", "n", "mean", "variance", "skew", "kurtosis", "min", "max"
    );
    for (name, m) in by_city.iter().chain([(&"all".to_string(), &all)]) {
        println!(
            "{name:<9} {:>7} {:>7.4} {:>8.4} {:>6.3} {:>8.3} {:>5.2} {:>6.2}",
            m.n,
            m.mean,
            m.variance(),
            m.skewness(),
            m.kurtosis(),
            m.min,
            m.max
        );
        let fields = [
            m.mean,
            m.variance(),
            m.skewness(),
            m.kurtosis(),
            m.min,
            m.max,
        ];
        let mut row = vec![name.clone(), m.n.to_string()];
        row.extend(fields.iter().map(|v| format!("{v:.17e}")));
        out.write_record(&row)?;
    }
    out.flush()?;
    println!(
        "one pass over {} rides, then 5 merges: {elapsed:.0} ms",
        all.n
    );
    Ok(())
}
