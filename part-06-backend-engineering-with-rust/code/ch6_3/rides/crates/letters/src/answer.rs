//! The other direction is easier: we know how long our own letters are.

use std::cell::RefCell;
use std::fmt::Write;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

/// An answer, before it is written.
#[derive(Debug, Clone)]
pub struct Answer<'a> {
    /// What has become of the wish?
    pub status: u16,
    /// What is it: JSON, a picture, or nothing at all?
    pub kind: Option<&'a str>,
    /// Which methods would be possible here?
    pub allow: Option<&'a str>,
    /// The rest of the letter.
    pub body: &'a [u8],
    /// Does somebody only want to see the head?
    pub only_head: bool,
    /// Will we hang up after this letter?
    pub last: bool,
    /// How long have we needed for it?
    pub took: Duration,
}

impl Answer<'_> {
    /// The whole letter, sign by sign.
    #[must_use]
    pub fn signs(&self) -> Vec<u8> {
        let mut head = String::with_capacity(160);
        let Self { status, body, .. } = self;
        let _ = write!(head, "HTTP/1.1 {status} {}\r\ndate: ", name(*status));
        CLOCK.with_borrow_mut(|clock| head.push_str(clock.now()));
        let _ = write!(head, "\r\nserver-timing: desk;dur={:.2}", self.took.as_secs_f64() * 1e3);
        if *status != 204 {
            let _ = write!(head, "\r\ncontent-length: {}", body.len());
        }
        for (field, value) in [("content-type", self.kind), ("allow", self.allow)] {
            if let Some(value) = value {
                let _ = write!(head, "\r\n{field}: {value}");
            }
        }
        head.push_str(if self.last { "\r\nconnection: close\r\n\r\n" } else { "\r\n\r\n" });
        let mut signs = head.into_bytes();
        if !self.only_head {
            signs.extend_from_slice(body);
        }
        signs
    }
}

fn name(status: u16) -> &'static str {
    match status {
        200 => "OK",
        201 => "Created",
        202 => "Accepted",
        204 => "No Content",
        400 => "Bad Request",
        401 => "Unauthorized",
        404 => "Not Found",
        405 => "Method Not Allowed",
        408 => "Request Timeout",
        409 => "Conflict",
        413 => "Content Too Large",
        415 => "Unsupported Media Type",
        422 => "Unprocessable Content",
        431 => "Request Header Fields Too Large",
        501 => "Not Implemented",
        503 => "Service Unavailable",
        505 => "HTTP Version Not Supported",
        _ => "",
    }
}

/// Every answer carries a date, and it changes only once in a second.
#[derive(Default)]
struct Clock {
    second: u64,
    text: String,
}

thread_local! {
    static CLOCK: RefCell<Clock> = RefCell::default();
}

impl Clock {
    fn now(&mut self) -> &str {
        let second = SystemTime::now().duration_since(UNIX_EPOCH).map_or(0, |time| time.as_secs());
        if second != self.second || self.text.is_empty() {
            *self = Self { second, text: date(second) };
        }
        &self.text
    }
}

/// So many seconds after 1970, as HTTP writes it: `Tue, 29 Dec 2026 07:24:00 GMT`.
#[must_use]
pub fn date(second: u64) -> String {
    let (days, rest) = (second / 86_400, second % 86_400);
    let weekday = ["Thu", "Fri", "Sat", "Sun", "Mon", "Tue", "Wed"][days as usize % 7];
    let (mut year, mut day) = (1970, days);
    let leap = |year: u64| {
        year.is_multiple_of(4) && (!year.is_multiple_of(100) || year.is_multiple_of(400))
    };
    while day >= 365 + u64::from(leap(year)) {
        day -= 365 + u64::from(leap(year));
        year += 1;
    }
    let months = [
        ("Jan", 31),
        ("Feb", 28 + u64::from(leap(year))),
        ("Mar", 31),
        ("Apr", 30),
        ("May", 31),
        ("Jun", 30),
        ("Jul", 31),
        ("Aug", 31),
        ("Sep", 30),
        ("Oct", 31),
        ("Nov", 30),
        ("Dec", 31),
    ];
    let mut month = "";
    for (name, length) in months {
        month = name;
        if day < length {
            break;
        }
        day -= length;
    }
    let (hour, minute, second) = (rest / 3_600, rest / 60 % 60, rest % 60);
    let day = day + 1;
    format!("{weekday}, {day:02} {month} {year} {hour:02}:{minute:02}:{second:02} GMT")
}
