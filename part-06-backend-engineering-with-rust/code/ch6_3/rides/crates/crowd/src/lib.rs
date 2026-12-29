//! A crowd of guests with phones, and a clock. One thread is enough for all of them, because a
//! phone has nothing to do but to wait.
//!
//! There are two kinds of crowds. In the first one, everybody writes his next letter when he has
//! his answer: it shows how much a server can do. In the second one, the letters come when they
//! come, whether the server has time or not. This is what happens in the evening, and only this
//! crowd shows how long people wait.

pub mod phone;
pub mod spread;

use mio::net::TcpStream;
use mio::{Events, Interest, Poll, Token};
use phone::Phone;
use serde::Serialize;
use spread::Spread;
use std::collections::BTreeMap;
use std::io;
use std::net::SocketAddr;
use std::thread::sleep;
use std::time::{Duration, Instant};

/// What shall they do?
#[derive(Debug, Clone)]
pub struct Plan {
    /// Where is the door?
    pub door: SocketAddr,
    /// The letter. `{n}` in it becomes the next number.
    pub letter: String,
    /// The numbers: the first one, and how many. After the last one comes the first one again.
    pub numbers: (u64, u64),
    /// So many lines.
    pub lines: usize,
    /// So many letters on every line, before the first answer is there.
    pub ahead: usize,
    /// So many letters in a second, on all lines together. 0: as many as possible.
    pub rate: u64,
    /// So long before we look at the clock.
    pub warm: Duration,
    /// So long do we count.
    pub time: Duration,
    /// Waits above this are late.
    pub late: Duration,
}

/// What has happened?
#[derive(Debug, Serialize)]
pub struct Report {
    /// All answers that we have counted.
    pub answers: u64,
    /// Answers in one second.
    pub per_second: f64,
    /// How often did we hear which number? `0` is a line that died.
    pub statuses: BTreeMap<u16, u64>,
    /// Half of them waited no longer than this, in milliseconds.
    pub p50: f64,
    /// 90 of 100.
    pub p90: f64,
    /// 99 of 100.
    pub p99: f64,
    /// 999 of 1000.
    pub p999: f64,
    /// The longest wait of all.
    pub longest: f64,
    /// The share of those who waited too long.
    pub late: f64,
}

/// Lets the crowd write, and looks at the clock.
///
/// # Errors
/// If nobody opens the door.
pub fn run(plan: &Plan) -> io::Result<Report> {
    let mut poll = Poll::new()?;
    let mut events = Events::with_capacity(1_024);
    let mut phones = Vec::with_capacity(plan.lines);
    for number in 0..plan.lines {
        phones.push(call(plan, &poll, number)?);
    }
    let parts: Vec<&str> = plan.letter.split("{n}").collect();
    let mut next_number = (0..plan.numbers.1.max(1)).cycle().map(|n| n + plan.numbers.0);
    let mut letter = || match parts.as_slice() {
        [whole] => whole.to_string(),
        parts => parts.join(&next_number.next().unwrap_or_default().to_string()),
    };

    // Between two planned letters. Without a rate, nobody plans anything.
    let gap = 1_000_000_000_u64.checked_div(plan.rate).map(Duration::from_nanos);
    let begin = Instant::now();
    let (count_from, until) = (begin + plan.warm, begin + plan.warm + plan.time);
    let (mut spread, mut statuses) = (Spread::default(), BTreeMap::new());
    let (mut planned, mut signs) = (0_u32, vec![0; 65_536]);
    if gap.is_none() {
        for phone in &mut phones {
            (0..plan.ahead).try_for_each(|_| phone.write(letter().as_bytes(), begin))?;
        }
    }
    loop {
        let now = Instant::now();
        if now >= until {
            break;
        }
        if let Some(gap) = gap {
            // Everybody has a phone of his own, and the guests take turns. Whoever still waits for
            // his last answer writes later, but his clock is already running.
            loop {
                let due = begin + gap * planned;
                if due > now {
                    break;
                }
                let number = planned as usize % plan.lines;
                planned += 1;
                phones[number].planned.push_back(due);
                if phones[number].write_next(&mut letter).is_err() {
                    *statuses.entry(0).or_default() += 1;
                    phones[number] = call(plan, &poll, number)?;
                }
            }
            poll.poll(&mut events, Some(Duration::ZERO))?;
            if events.is_empty() {
                sleep(Duration::from_micros(50));
            }
        } else {
            poll.poll(&mut events, Some(until - now))?;
        }
        for event in &events {
            let Token(number) = event.token();
            let phone = &mut phones[number];
            let mut alive = phone.push().and_then(|()| phone.listen(&mut signs)).is_ok();
            let now = Instant::now();
            while let Some((status, since)) = phone.answer() {
                if now >= count_from {
                    spread.add(now - since);
                    *statuses.entry(status).or_default() += 1;
                }
                let next = match gap {
                    None => phone.write(letter().as_bytes(), now),
                    Some(_) => phone.write_next(&mut letter),
                };
                alive = alive && next.is_ok();
            }
            if !alive {
                *statuses.entry(0).or_default() += 1;
                *phone = call(plan, &poll, number)?;
                if gap.is_none() {
                    (0..plan.ahead).try_for_each(|_| phone.write(letter().as_bytes(), now))?;
                }
            }
        }
    }
    // Whoever still waits at the end belongs to the spread, too.
    let waiting = phones.iter().flat_map(|phone| phone.since.iter().chain(&phone.planned));
    for since in waiting.filter(|_| gap.is_some()) {
        spread.add(until.saturating_duration_since(*since));
    }
    Ok(Report {
        answers: spread.count(),
        per_second: spread.count() as f64 / plan.time.as_secs_f64(),
        statuses,
        p50: spread.at(500),
        p90: spread.at(900),
        p99: spread.at(990),
        p999: spread.at(999),
        longest: spread.at(1_000),
        late: spread.longer_than(plan.late) as f64 / spread.count().max(1) as f64,
    })
}

/// A new line to the door.
fn call(plan: &Plan, poll: &Poll, number: usize) -> io::Result<Phone> {
    let line = std::net::TcpStream::connect(plan.door)?;
    line.set_nodelay(true)?;
    line.set_nonblocking(true)?;
    let mut line = TcpStream::from_std(line);
    poll.registry().register(&mut line, Token(number), Interest::READABLE | Interest::WRITABLE)?;
    Ok(Phone::new(line))
}
