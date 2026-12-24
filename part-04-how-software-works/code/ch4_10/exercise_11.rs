//! The line `Date` for an answer. The standard library of Rust has no calendar.

use std::time::{Duration, SystemTime, UNIX_EPOCH};

const DAYS: [&str; 7] = ["Thu", "Fri", "Sat", "Sun", "Mon", "Tue", "Wed"];
const MONTHS: [&str; 12] =
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

fn length_of_year(year: u64) -> u64 {
    if year % 4 == 0 && (year % 100 != 0 || year % 400 == 0) { 366 } else { 365 }
}

fn length_of_month(year: u64, month: usize) -> u64 {
    match month {
        1 => length_of_year(year) - 337,
        3 | 5 | 8 | 10 => 30,
        _ => 31,
    }
}

pub fn http_date(time: SystemTime) -> String {
    let seconds = time.duration_since(UNIX_EPOCH).unwrap_or(Duration::ZERO).as_secs();
    let (mut day, second) = (seconds / 86_400, seconds % 86_400);
    let name = DAYS[day as usize % 7]; // January 1, 1970, was a Thursday
    let (mut year, mut month) = (1970, 0);
    while day >= length_of_year(year) {
        day -= length_of_year(year);
        year += 1;
    }
    while day >= length_of_month(year, month) {
        day -= length_of_month(year, month);
        month += 1;
    }
    let (hour, minute, second) = (second / 3600, second / 60 % 60, second % 60);
    let (day, month) = (day + 1, MONTHS[month]);
    format!("{name}, {day:02} {month} {year} {hour:02}:{minute:02}:{second:02} GMT")
}

fn main() {
    // Without a word: now. Otherwise, the seconds since the beginning of 1970.
    for word in std::env::args().skip(1) {
        let seconds = word.parse().expect("a number of seconds");
        println!("{}", http_date(UNIX_EPOCH + Duration::from_secs(seconds)));
    }
    if std::env::args().len() == 1 {
        println!("{}", http_date(SystemTime::now()));
    }
}
