//! Chapter 3.3: the cleaning rules of the Python pipeline, written again in Rust.

use jiff::civil::DateTime;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, HashMap, HashSet};
use unicode_normalization::UnicodeNormalization;

#[derive(Debug, Clone, Deserialize, Serialize)]
pub struct Ride {
    pub ride_id: i64,
    pub city: String,
    pub start: String,
    pub distance_km: Option<f64>,
    pub duration_min: Option<f64>,
    pub fare_eur: Option<f64>,
    pub payment: String,
    pub rating: Option<f64>,
}

/// City name -> (base fare, price per km).
pub type Tariffs = HashMap<String, (f64, f64)>;
/// Counts of every change, under the same names as the Python report.
pub type Report = BTreeMap<String, u64>;

const MAX_KM: f64 = 100.0;
const MIN_KMH: f64 = 1.0;
const MAX_KMH: f64 = 150.0;
const FARE_UNKNOWN: f64 = 999.99;
const MAX_FARE_GAP: f64 = 25.0;

/// Map a label to its canonical name after NFC, trimming and lower-casing; `None` if nobody mapped it.
pub fn canonical<'a>(label: &str, table: &'a [(&str, &str)]) -> Option<&'a str> {
    let key: String = label.nfc().collect::<String>().trim().to_lowercase();
    table
        .iter()
        .find(|(alias, _)| *alias == key)
        .map(|(_, name)| *name)
}

pub const CITY: [(&str, &str); 9] = [
    ("lisbon", "Lisbon"),
    ("lisboa", "Lisbon"),
    ("madrid", "Madrid"),
    ("porto", "Porto"),
    ("oporto", "Porto"),
    ("seville", "Seville"),
    ("sevilla", "Seville"),
    ("valencia", "Valencia"),
    ("valència", "Valencia"),
];
pub const PAYMENT: [(&str, &str); 3] =
    [("card", "card"), ("credit card", "card"), ("cash", "cash")];

fn add(report: &mut Report, key: &str, n: u64) {
    *report.entry(key.to_string()).or_insert(0) += n;
}

/// Clean rides with the same rules, in the same order, as `clean_rides` in ch3_3_pipeline.py.
pub fn clean(raw: Vec<Ride>, tariffs: &Tariffs) -> Result<(Vec<Ride>, Report), String> {
    let mut report = Report::new();
    add(&mut report, "rows in", raw.len() as u64);
    for key in [
        "city labels rewritten",
        "payment labels rewritten",
        "exact duplicates removed",
        "near duplicates removed",
        "distances in metres repaired",
        "durations in seconds repaired",
        "durations in hours repaired",
        "fares set to missing",
    ] {
        add(&mut report, key, 0);
    }

    // 1. Labels; an unmapped label stops the run
    let mut rows = Vec::with_capacity(raw.len());
    for mut r in raw {
        let city = canonical(&r.city, &CITY).ok_or(format!("unmapped city {:?}", r.city))?;
        let pay =
            canonical(&r.payment, &PAYMENT).ok_or(format!("unmapped payment {:?}", r.payment))?;
        add(
            &mut report,
            "city labels rewritten",
            u64::from(r.city != city),
        );
        add(
            &mut report,
            "payment labels rewritten",
            u64::from(r.payment != pay),
        );
        (r.city, r.payment) = (city.to_string(), pay.to_string());
        rows.push(r);
    }

    // 2. Exact duplicates: keep the first of identical rows
    let mut seen = HashSet::new();
    let n = rows.len();
    rows.retain(|r| seen.insert(format!("{r:?}")));
    add(
        &mut report,
        "exact duplicates removed",
        (n - rows.len()) as u64,
    );

    // 3. Near duplicates: same city, distance, fare and payment, started at most 60 s after the previous one
    let parse = |s: &str| s.parse::<DateTime>().map_err(|e| e.to_string());
    let mut times = Vec::with_capacity(rows.len());
    for r in &rows {
        times.push(parse(&r.start)?);
    }
    let mut order: Vec<usize> = (0..rows.len()).collect();
    order.sort_by_key(|&i| times[i]);
    let mut last: HashMap<String, DateTime> = HashMap::new();
    let mut drop = vec![false; rows.len()];
    for &i in &order {
        let r = &rows[i];
        let key = format!(
            "{}|{:?}|{:?}|{}",
            r.city, r.distance_km, r.fare_eur, r.payment
        );
        if let Some(prev) = last.insert(key, times[i]) {
            drop[i] = times[i].duration_since(prev).as_millis() <= 60_000;
        }
    }
    add(
        &mut report,
        "near duplicates removed",
        drop.iter().filter(|&&d| d).count() as u64,
    );
    let mut kept: Vec<Ride> = rows
        .into_iter()
        .zip(drop)
        .filter(|(_, d)| !d)
        .map(|(r, _)| r)
        .collect();

    // 4. Values: distance first, then duration (from speed), then fare (from the city's tariff)
    for r in &mut kept {
        if let Some(d) = r.distance_km.filter(|&d| d > MAX_KM) {
            r.distance_km = Some(d / 1000.0);
            add(&mut report, "distances in metres repaired", 1);
        }
        if let (Some(d), Some(t)) = (r.distance_km, r.duration_min) {
            let speed = d / (t / 60.0);
            if speed < MIN_KMH {
                r.duration_min = Some(t / 60.0);
                add(&mut report, "durations in seconds repaired", 1);
            } else if speed > MAX_KMH {
                r.duration_min = Some(t * 60.0);
                add(&mut report, "durations in hours repaired", 1);
            }
        }
        if let Some(f) = r.fare_eur {
            let (base, per_km) = tariffs[&r.city];
            let far = r
                .distance_km
                .is_some_and(|d| (f - (base + per_km * d)).abs() > MAX_FARE_GAP);
            if f == FARE_UNKNOWN || far {
                r.fare_eur = None;
                add(&mut report, "fares set to missing", 1);
            }
        }
    }
    kept.sort_by_key(|r| r.ride_id);
    add(&mut report, "rows out", kept.len() as u64);
    Ok((kept, report))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn ride(id: i64, city: &str, start: &str, km: f64, min: f64, fare: f64) -> Ride {
        Ride {
            ride_id: id,
            city: city.into(),
            start: start.into(),
            distance_km: Some(km),
            duration_min: Some(min),
            fare_eur: Some(fare),
            payment: "Card".into(),
            rating: None,
        }
    }

    fn tariffs() -> Tariffs {
        HashMap::from([("Lisbon".to_string(), (3.25, 0.95))])
    }

    #[test]
    fn labels_are_normalized_and_unknown_ones_refused() {
        assert_eq!(canonical(" LISBOA ", &CITY), Some("Lisbon"));
        assert_eq!(canonical("Vale\u{300}ncia", &CITY), Some("Valencia"));
        let bad = vec![ride(1, "Coimbra", "2026-01-01T10:00:00", 2.0, 8.0, 5.0)];
        assert!(clean(bad, &tariffs()).is_err());
    }

    #[test]
    fn repairs_and_duplicates() {
        let rows = vec![
            ride(1, "lisbon", "2026-01-01T10:00:00", 2.0, 8.0, 5.15),
            ride(1, "lisbon", "2026-01-01T10:00:00", 2.0, 8.0, 5.15), // exact copy
            ride(2, "Lisboa", "2026-01-01T10:00:20", 2.0, 8.0, 5.15), // booked again 20 s later
            ride(3, "Lisbon", "2026-01-02T10:00:00", 3000.0, 12.0, 6.1), // metres
            ride(4, "Lisbon", "2026-01-03T10:00:00", 3.0, 720.0, 6.1), // seconds
            ride(5, "Lisbon", "2026-01-04T10:00:00", 3.0, 0.2, 999.99), // hours, unknown fare
        ];
        let (out, report) = clean(rows, &tariffs()).unwrap();
        assert_eq!(
            out.iter().map(|r| r.ride_id).collect::<Vec<_>>(),
            vec![1, 3, 4, 5]
        );
        assert_eq!(out[1].distance_km, Some(3.0));
        assert_eq!(out[2].duration_min, Some(12.0));
        assert_eq!(out[3].duration_min, Some(12.0));
        assert_eq!(out[3].fare_eur, None);
        assert_eq!(report["exact duplicates removed"], 1);
        assert_eq!(report["near duplicates removed"], 1);
    }
}
