//! The application. It has never heard of sockets, threads and tasks.

use crate::talk::{Question, Reply};
use std::hint::black_box;
use std::sync::Mutex;
use std::time::{Duration, Instant};

const FARES: [(&str, u32, f64); 3] = // in cents
    [("Lisbon", 325, 95.0), ("Madrid", 350, 110.0), ("Porto", 300, 90.0)];

/// The price in cents, if Rides can offer this ride.
pub fn price(city: &str, km: &str) -> Option<u32> {
    let (_, start, per_km) = FARES.iter().find(|(name, ..)| *name == city)?;
    let km: f64 = km.parse().ok()?;
    (0.0 < km && km <= 100.0).then(|| start + (per_km * km).round() as u32)
}

#[derive(Default)]
pub struct Rides {
    list: Mutex<Vec<String>>, // many threads may come at the same time
}

impl Rides {
    pub fn answer(&self, question: &Question) -> Reply {
        let target = question.head.target;
        let (path, query) = target.split_once('?').unwrap_or((target, ""));
        match (question.head.method, path) {
            ("GET" | "HEAD", "/") => Reply::new(200, "text/html; charset=utf-8", self.page()),
            ("GET" | "HEAD", "/price") => match order(query) {
                Some((_, cents)) => Reply::text(200, euros(cents)),
                None => Reply::text(422, "Rides cannot offer this ride\n"),
            },
            ("POST", "/rides") => match str::from_utf8(question.body).ok().and_then(order) {
                Some((city, cents)) => {
                    self.list.lock().unwrap().push(format!("{city}, {}", euros(cents)));
                    Reply::text(201, format!("Your ride costs {}", euros(cents)))
                }
                None => Reply::text(422, "Rides cannot offer this ride\n"),
            },
            ("GET" | "HEAD", "/map") => Reply::new(200, "image/png", vec![0; 400_000]),
            ("GET" | "HEAD", "/report") => {
                calculate(Duration::from_millis(200));
                Reply::text(200, "The report is ready\n")
            }
            (_, "/" | "/price" | "/rides" | "/map" | "/report") => {
                Reply::text(405, "This is not possible here\n")
            }
            _ => Reply::text(404, "There is nothing here\n"),
        }
    }

    fn page(&self) -> String {
        let list = self.list.lock().unwrap();
        let rides: String = list.iter().rev().map(|ride| format!("<li>{ride}")).collect();
        format!(
            "<!doctype html><title>Rides</title><h1>Rides</h1>\n\
             <form method=\"post\" action=\"/rides\">\n\
             <input name=\"city\" value=\"Lisbon\"> <input name=\"km\" value=\"6.4\"> km\n\
             <button>Request ride</button></form>\n<ul>{rides}</ul>\n"
        )
    }
}

/// From "city=Lisbon&km=6.4" to a city that we know, and a price.
fn order(text: &str) -> Option<(&str, u32)> {
    let field = |name| text.split('&').find_map(|pair| pair.strip_prefix(name));
    let city = field("city=")?;
    Some((city, price(city, field("km=")?)?))
}

fn euros(cents: u32) -> String {
    format!("{}.{:02}\n", cents / 100, cents % 100)
}

/// Keeps a core busy.
fn calculate(time: Duration) {
    let begin = Instant::now();
    while begin.elapsed() < time {
        black_box((0..black_box(1_000_u64)).fold(0, |sum, number| black_box(sum + number)));
    }
}
